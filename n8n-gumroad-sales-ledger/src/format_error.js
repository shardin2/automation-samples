// Node: "Format Alert" (Code) in the error-handler workflow
const e = $input.first().json;
const wf = (e.workflow && e.workflow.name) || 'unknown workflow';
const node = (e.execution && e.execution.lastNodeExecuted) || 'unknown node';
const msg = (e.execution && e.execution.error && e.execution.error.message) || 'no message';
const url = (e.execution && e.execution.url) || '';
return [{ json: { text: `:rotating_light: *${wf}* failed at *${node}*\n> ${msg}\n${url}` } }];
