"""Build the n8n workflow so that n8n and the LangSmith run share one prompt and schema."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "langsmith/extraction_config.json").read_text(encoding="utf-8"))
DATA_URL = ("https://raw.githubusercontent.com/s-rostovskyi/evidence-based-pmo/main/"
            "data/project_documents_synthetic.json")

PREPARE = "const config = " + json.dumps(CONFIG) + r""";
let cases = $input.first().json.data ?? $input.all().map(i => i.json);
if (typeof cases === 'string') cases = JSON.parse(cases);
// The held-out test set is never used in this workflow.
return cases.filter(c => c.split === 'dev').map(c => {
  const { reference, ...project } = c; // Reference answers never reach the LLM.
  return { json: { project, request: {
    model: config.model, temperature: 0,
    messages: [
      { role: 'system', content: config.system_prompt },
      { role: 'user', content: JSON.stringify({
          planned_commissioning_date: project.planned_commissioning_date,
          documents: project.documents }) }
    ],
    response_format: { type: 'json_schema', json_schema: {
      name: 'commissioning_evidence', strict: true, schema: config.schema } }
  } } };
});"""

RULES = r"""// Estimates: red below 30 days of buffer, amber from 30 to 89, green from 90.
const RED_BELOW = 30, AMBER_BELOW = 90, DAY = 86400000;
const MONTHS = ['January','February','March','April','May','June','July',
  'August','September','October','November','December'];
const norm = s => String(s ?? '').replace(/\s+/g, ' ').trim();
const prepared = $('Prepare LLM requests').all();

return $input.all().map((item, i) => {
  const p = prepared[i].json.project;
  let e = {}, expected = null, problem = null;
  try {
    e = JSON.parse(item.json.choices[0].message.content);
    if (e.evidence_type === 'none') problem = 'No commissioning date in the evidence';
    else {
      const doc = p.documents.find(d => d.source_id === e.source_id);
      const quote = norm(e.quote);
      if (!doc || !quote || !norm(doc.text).includes(quote)) problem = 'Quote not found in the cited source';
      else if (e.evidence_type === 'explicit_date') {
        const d = new Date(e.commissioning_date + 'T00:00:00Z');
        const valid = !isNaN(d) && d.toISOString().slice(0, 10) === e.commissioning_date;
        const written = valid ? `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}` : null;
        if (!valid || !new RegExp('(^|\\D)' + written + '(\\D|$)').test(quote)) problem = 'Date not found in the quote';
        else expected = d;
      } else {
        if (!Number.isInteger(e.offset_days) || !new RegExp('(^|\\D)' + e.offset_days + ' days').test(quote))
          problem = 'Number of days not found in the quote';
        else expected = new Date(Date.parse(p.planned_commissioning_date + 'T00:00:00Z') + e.offset_days * DAY);
      }
    }
  } catch (err) { problem = 'AI call failed or returned an invalid response'; }

  const buffer = expected ? Math.round((Date.parse(p.deadline + 'T00:00:00Z') - expected) / DAY) : null;
  const status = buffer === null ? 'NO_EVIDENCE'
    : buffer < RED_BELOW ? 'RED' : buffer < AMBER_BELOW ? 'AMBER' : 'GREEN';
  return { json: {
    project_id: p.project_id, project_name: p.project_name,
    reported_status: p.reported_status, evidence_status: status,
    deadline: p.deadline, expected_date: expected ? expected.toISOString().slice(0, 10) : null,
    buffer_days: buffer, source_id: problem ? null : e.source_id,
    quote: problem ? null : e.quote, rationale: problem ?? e.rationale,
    watermelon_flag: p.reported_status === 'GREEN' && status === 'RED',
    approval_status: 'PENDING_PM_APPROVAL', data_label: 'synthetic'
  } };
});"""

ALERT = r"""return $input.all().map(({ json: r }) => ({ json: { ...r,
  alert_draft: `${r.project_name}: reported ${r.reported_status}, evidence status ${r.evidence_status}. ` +
    (r.source_id ? `${r.buffer_days} days of buffer. Source ${r.source_id}: "${r.quote}"`
                 : `${r.rationale}. Please check this project.`)
} }));"""

READY = "return $input.all().map(({ json }) => ({ json: { ...json, alert_draft: null } }));"


def node(nid, name, kind, version, pos, params, **extra):
    return {"id": nid, "name": name, "type": f"n8n-nodes-base.{kind}", "typeVersion": version,
            "position": pos, "parameters": params, **extra}


RETRY = {"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 2000}
nodes = [
    node("n01", "Weekly schedule", "scheduleTrigger", 1.2, [0, 0], {"rule": {"interval": [
        {"field": "weeks", "triggerAtDay": [1], "triggerAtHour": 7}]}}),
    node("n02", "Run manually", "manualTrigger", 1, [0, 208], {}),
    node("n03", "Load synthetic documents", "httpRequest", 4.2, [240, 112],
         {"url": DATA_URL, "options": {"timeout": 30000,
          "response": {"response": {"responseFormat": "text"}}}}, **RETRY),
    node("n04", "Prepare LLM requests", "code", 2, [480, 112], {"jsCode": PREPARE}),
    node("n05", "Extract evidence with LLM", "httpRequest", 4.2, [720, 112], {
        "method": "POST", "url": "https://api.openai.com/v1/chat/completions",
        # Select the OpenAI credential in n8n after import. Never store its ID or name here.
        "authentication": "predefinedCredentialType", "nodeCredentialType": "openAiApi",
        "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify($json.request) }}",
        "options": {"timeout": 60000}}, onError="continueRegularOutput", **RETRY),
    node("n06", "Check evidence and set status", "code", 2, [960, 112], {"jsCode": RULES}),
    node("n07", "Needs attention?", "if", 2.2, [1200, 112], {"conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
        "combinator": "and", "conditions": [{"id": "c1",
            "leftValue": "={{ ['RED', 'NO_EVIDENCE'].includes($json.evidence_status) }}",
            "rightValue": "", "operator": {"type": "boolean", "operation": "true",
                                           "singleValue": True}}]}, "options": {}}),
    node("n08", "Draft alert for PM", "code", 2, [1440, 0], {"jsCode": ALERT}),
    node("n09", "Draft status for PM", "code", 2, [1440, 208], {"jsCode": READY}),
]
LINKS = [(0, 2), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6)]
connections = {nodes[a]["name"]: {"main": [[{"node": nodes[b]["name"], "type": "main", "index": 0}]]}
               for a, b in LINKS}
connections["Needs attention?"] = {"main": [
    [{"node": "Draft alert for PM", "type": "main", "index": 0}],
    [{"node": "Draft status for PM", "type": "main", "index": 0}]]}
workflow = {"id": "evidencePmoPoc01", "name": "Evidence-Based PMO: weekly status POC",
            "nodes": nodes, "connections": connections,
            # Do not save execution data, because real documents may contain personal data.
            "settings": {"executionOrder": "v1", "binaryMode": "separate",
                         "saveDataSuccessExecution": "none", "saveDataErrorExecution": "none"},
            "pinData": {}, "active": False}

if __name__ == "__main__":
    out = ROOT / "n8n/workflow.json"
    out.write_text(json.dumps(workflow, indent=2) + "\n", encoding="utf-8")
    print("Wrote", out.name, "with", len(nodes), "nodes")
