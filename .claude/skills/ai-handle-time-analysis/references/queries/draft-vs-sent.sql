-- Draft against sent text for one send day of AI-drafted provider messages. Runs through scripts/pull_by_day.py.
-- Every ID comes back as one row. A send it can't compare has outcome 'unmatched' and a reason, and stays out of
-- analysis_table.csv. Count those in sql/draft_match.result. Message text comes back only for the labeled sample.
--
-- Save a copy to <run>/sql/ and replace SAMPLE_PER_10000 and SAMPLE_SEED with the run-config.json `sample` values.
-- pull_by_day.py fills {day} and @ids. {day} is the UTC day the message was created.
-- @ids holds one string per drafted send from the population query: "message_id|task_id|action_type", lowercased.
--
-- A send that used a draft carries data.draft_trace_id and joins on it. A send where the draft was shown and the
-- provider typed their own has no tag and joins on task_id and action_type, taking the latest draft. With tags hidden
-- on 2026-12-28 sends, that rule picked the tagged draft on 4,798 of 5,057 (95%). The output marks these tagged=false.
-- The trace window looks back 3 days from {day}. Dry-run first: the upper bound is about 205 GB per send day.
-- Stop if more than 1% of a day's IDs come back unmatched.
--
-- Thresholds (accepted 0.95, replaced 0.3) and strip patterns mirror the profile. Change them together.
WITH ids AS (
  SELECT k AS id_key,
    SPLIT(k, '|')[OFFSET(0)] AS message_id_l,
    SAFE_CAST(SPLIT(k, '|')[OFFSET(1)] AS INT64) AS task_id,
    SPLIT(k, '|')[OFFSET(2)] AS action_type
  FROM UNNEST(@ids) AS k
),
m AS (
  SELECT id AS message_id, body, created_at, JSON_VALUE(data, '$.draft_trace_id') AS draft_trace_id
  FROM `clubroom-prod.bi.base_store_messages`
  WHERE DATE(created_at) = '{day}' AND modified_on >= TIMESTAMP('{day}')
    AND LOWER(id) IN (SELECT message_id_l FROM ids)
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY modified_on DESC) = 1
),
t AS (
  SELECT LOWER(REPLACE(trace_id, 'tr-', '')) AS trace_key, span_name, landed_at,
    SAFE_CAST(JSON_VALUE(request_messages, '$.request.snapshot.task_details.task_id') AS INT64) AS task_id,
    JSON_VALUE(request_messages, '$.request.provider_action.action_type') AS action_type,
    JSON_VALUE(response_content, '$.message_response') AS draft,
    JSON_VALUE(response_content, '$.metadata.llm.models[0].model') AS model,
    JSON_VALUE(response_content, '$.metadata.llm.arm') AS llm_arm
  FROM `hims-prod-genai.otel_traces.traces_clinician_support_spans`
  WHERE landed_at >= TIMESTAMP(DATE_SUB(DATE '{day}', INTERVAL 3 DAY))
    AND landed_at < TIMESTAMP(DATE_ADD(DATE '{day}', INTERVAL 1 DAY))
    AND span_name IN ('generate_provider_message', 'generate_provider_message_endpoint')
),
t1 AS (
  SELECT * FROM t
  WHERE draft IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (PARTITION BY trace_key
    ORDER BY IF(span_name = 'generate_provider_message', 0, 1), landed_at DESC) = 1
),
matched AS (
  SELECT i.id_key, m.message_id, m.body, t1.draft, t1.model, t1.llm_arm, t1.trace_key, TRUE AS tagged
  FROM ids i
  JOIN m ON LOWER(m.message_id) = i.message_id_l
  JOIN t1 ON t1.trace_key = LOWER(REPLACE(m.draft_trace_id, 'tr-', ''))
  UNION ALL
  SELECT i.id_key, m.message_id, m.body, t1.draft, t1.model, t1.llm_arm, t1.trace_key, FALSE AS tagged
  FROM ids i
  JOIN m ON LOWER(m.message_id) = i.message_id_l AND m.draft_trace_id IS NULL
  JOIN t1 ON t1.task_id = i.task_id AND t1.action_type = i.action_type
  QUALIFY ROW_NUMBER() OVER (PARTITION BY i.id_key ORDER BY t1.landed_at DESC) = 1
),
who AS (
  SELECT id AS message_id, emr_user_id
  FROM `clubroom-prod.bi.emr_message_details`
  WHERE DATE(created_at) = '{day}' AND is_clinician = 1 AND is_care_coach = 0 AND is_cx = 0
  QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY emr_user_id) = 1
),
cc AS (
  SELECT clinician_id, clinician_type, clinician_first_name, clinician_last_name
  FROM `clubroom-prod.bi.clinicians_core`
  QUALIFY ROW_NUMBER() OVER (PARTITION BY clinician_id ORDER BY clinician_type) = 1
),
filled AS (
  SELECT x.id_key, x.message_id, who.emr_user_id AS provider_id, x.model, x.llm_arm, x.trace_key, x.tagged, x.body AS sent_text,
    IF(cc.clinician_type IN ('NP', 'MD', 'DO'),
      REPLACE(x.draft, '{{provider_intro}}', CONCAT("I'm ", cc.clinician_first_name, ' ', cc.clinician_last_name, ', a ',
        IF(cc.clinician_type = 'NP', 'licensed nurse practitioner', 'licensed physician'),
        ', and it is my pleasure to support you with your care today.')),
      x.draft) AS filled_draft
  FROM matched x
  JOIN who USING (message_id)
  LEFT JOIN cc ON cc.clinician_id = who.emr_user_id
),
stripped AS (
  SELECT *,
    TRIM(REGEXP_REPLACE(REGEXP_REPLACE(filled_draft,
      r'(?s)DETAILS ON YOUR TREATMENT.*$|\{\{provider_intro\}\}|\[\[PROVIDER TO INSERT[^\]]*\]\]', ' '), r'\s+', ' ')) AS draft_compared,
    TRIM(REGEXP_REPLACE(REGEXP_REPLACE(sent_text, r'(?s)DETAILS ON YOUR TREATMENT.*$', ' '), r'\s+', ' ')) AS sent_compared
  FROM filled
),
words AS (
  SELECT *,
    ARRAY(SELECT DISTINCT w FROM UNNEST(SPLIT(draft_compared, ' ')) AS w WHERE w != '') AS d,
    ARRAY(SELECT DISTINCT w FROM UNNEST(SPLIT(sent_compared, ' ')) AS w WHERE w != '') AS s
  FROM stripped
),
overlap AS (
  SELECT *, (SELECT COUNT(*) FROM UNNEST(d) AS a JOIN UNNEST(s) AS b ON a = b) AS inter FROM words
),
scored AS (
  SELECT *,
    SAFE_DIVIDE(inter, ARRAY_LENGTH(d) + ARRAY_LENGTH(s) - inter) AS jaccard,
    ABS(MOD(FARM_FINGERPRINT(CONCAT(message_id, 'SAMPLE_SEED')), 10000)) < SAMPLE_PER_10000 AS in_sample
  FROM overlap
)
SELECT i.id_key, COALESCE(s.message_id, m.message_id, i.message_id_l) AS message_id, s.provider_id,
  IF(s.id_key IS NULL, '', IFNULL(s.model, 'unknown')) AS model, s.llm_arm, s.trace_key, s.tagged,
  ROUND(s.jaccard, 4) AS jaccard,
  CASE WHEN s.id_key IS NULL THEN 'unmatched' WHEN s.jaccard >= 0.95 THEN 'accepted'
    WHEN s.jaccard < 0.3 THEN 'replaced' ELSE 'edited' END AS outcome,
  CASE WHEN s.id_key IS NOT NULL THEN '' WHEN m.message_id IS NULL THEN 'no_message'
    WHEN who.message_id IS NULL THEN 'not_clinician' ELSE 'no_trace' END AS unmatched_reason,
  IF(s.in_sample, 'yes', '') AS in_sample,
  IF(s.in_sample, s.filled_draft, '') AS filled_draft,
  IF(s.in_sample, s.sent_text, '') AS sent_text,
  IF(s.in_sample, s.draft_compared, '') AS draft_compared,
  IF(s.in_sample, s.sent_compared, '') AS sent_compared
FROM ids i
LEFT JOIN scored s ON s.id_key = i.id_key
LEFT JOIN m ON LOWER(m.message_id) = i.message_id_l
LEFT JOIN who ON who.message_id = m.message_id
