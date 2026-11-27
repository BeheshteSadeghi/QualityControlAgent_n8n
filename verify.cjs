const assert = require('node:assert/strict');
const workflow = require('./workflow.json');
const standards = require('./qc_standards_v1.0.json');

const code = workflow.nodes.find(node => node.type === 'n8n-nodes-base.code');
assert(code, 'The workflow needs a rule evaluation node');
const evaluate = new Function('$input', code.parameters.jsCode);

const upper = standards.Validation_Rules.V_RIPPLE_MAX.Max;
const payloads = [
  { Test_Code: 'V_CORE_STABILITY', Unit: 'V', Measured_Value: 3.3 },
  { Test_Code: 'V_RIPPLE_MAX', Unit: 'mVpp', Measured_Value: upper },
  { Test_Code: 'V_RIPPLE_MAX', Unit: 'mVpp', Measured_Value: upper + 4.1 },
  { Test_Code: 'NOISE_FLOOR', Unit: 'dBm', Measured_Value: -105 },
  { Test_Code: 'V_CORE_STABILITY', Unit: 'mV', Measured_Value: 3.3 },
  { Test_Code: 'unconfigured', Unit: 'V', Measured_Value: 1 },
];
const result = evaluate({ all: () => payloads.map(body => ({ json: { body } })) });
assert.deepEqual(result.map(row => row.json.Test_Result), ['PASS', 'PASS', 'FAIL', 'PASS', 'ERROR', 'ERROR']);
assert.equal(workflow.active, false);
assert(workflow.nodes.every(node => !node.credentials && !node.webhookId));
console.log('Checked six QC cases and the portable workflow settings.');
