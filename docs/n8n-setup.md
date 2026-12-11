# Connect NEXUS AI to n8n

NEXUS currently supports manual triggers of existing n8n workflows through production webhooks. It does not create workflows inside n8n or run a scheduler itself.

## 1. Prepare a workflow in n8n

1. Create a workflow in your n8n instance.
2. Add a Webhook trigger as the entry point.
3. Choose the HTTP method and expected payload format.
4. Add the workflow actions you want after the webhook trigger.
5. Configure authentication for the webhook where supported.
6. Save and publish/activate the workflow.
7. Copy its Production URL, not its temporary Test URL.

A test URL is intended for manual testing while the editor is listening. A production webhook is used by a saved/published workflow.

## 2. Register it in backend/.env

Set:

    N8N_ENABLED=true
    N8N_TIMEOUT_SECONDS=30
    N8N_WEBHOOKS_JSON={"daily_echo":{"name":"Daily Echo","description":"Run the daily information digest","url":"https://YOUR-N8N-HOST/webhook/YOUR-PRODUCTION-PATH","headers":{"X-Workflow-Token":"YOUR-WEBHOOK-TOKEN"}}}

Replace the example host, production path, and header name/token with your own values. Keep this configuration in backend/.env only. Do not commit real webhook URLs or secrets.

You can register more than one workflow by adding another JSON object beside daily_echo, with a unique key using letters, numbers, underscores, or hyphens.

For a local development n8n instance, an HTTP URL is accepted only for localhost/127.0.0.1/::1. Remote webhook destinations must use HTTPS.

## 3. Restart FastAPI and open Automations

Restart the backend after editing backend/.env, then open:

http://localhost:3000/automations

The registered workflow name and description appear in NEXUS. The webhook URL and authentication headers stay on the backend. Select a workflow, review its JSON payload, and press Run workflow to submit the explicit trigger request.

## 4. Review the execution record

NEXUS stores the trigger attempt, webhook HTTP status, timestamp, payload field names, a short error message on failure, and an execution reference if the webhook returns one.

A status of triggered means n8n accepted the webhook request. It does not prove all downstream workflow nodes finished successfully. Review the n8n Executions view for the detailed workflow run.

## Supported scope and later improvements

Current:
- List server-registered webhook workflows
- Manually trigger a selected workflow
- Record trigger success/failure in NEXUS
- View recent trigger records

Not yet included:
- Creating or editing n8n workflows from NEXUS
- Scheduling workflows from NEXUS
- Polling n8n for final downstream completion
- Automatic retry policies
- AI agents independently triggering workflows without a user-approved action
