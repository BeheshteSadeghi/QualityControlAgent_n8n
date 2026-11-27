# Electronics Production-Line Quality Control

Send measurements from an instrument CSV through rule-based quality checks. Each result is recorded in Google Sheets and out-of-range measurements are sent to Telegram.

![n8n workflow for validation, logging, and alerting](QC_Workflow.png)

## Try the sample data

Run the preprocessor with Python 3.10 or later. It prints JSON locally by default and uses the CSV packaged for the chosen line.

```sh
python Preprocessor_Script.py --line A
python Preprocessor_Script.py --line B
python Preprocessor_Script.py --line C
```

| Line | Test | Input summary | Example limits |
| --- | --- | --- | --- |
| A | Core voltage stability | Mean | 3.135–3.465 V |
| B | RF transmit power | Mean | 18–22 dBm |
| C | Output ripple | Maximum | 0–50 mVpp |

Pass `--csv path/to/readings.csv` to process another CSV. It must contain a numeric `Measured_Value` column. The example limits are in [qc_standards_v1.0.json](qc_standards_v1.0.json). Apply your equipment's approved specifications before using the workflow in production.

## Connect n8n

1. Import [workflow.json](workflow.json). Use a private webhook, or select Header Auth in the Webhook node with the header `X-QC-Secret` and set `N8N_QC_SECRET` locally.
2. In **Append row in sheet**, select a Google Sheets credential and the destination spreadsheet. Create a tab named `QC Log` with headers `Line_ID`, `DUT_SN`, `Test_Code`, `Measured_Value`, `Unit`, `Test_Time`, `Test_Result`, and `Reason`.
3. In **Send a text message**, set the Telegram bot credential and destination chat ID.
4. Start a test execution and set `N8N_WEBHOOK_URL` to the test URL. Run `python Preprocessor_Script.py --line C --send` to check the log and failure message, then use the production URL when the workflow is active.

The validation node emits `PASS`, `FAIL`, or `ERROR`. Use the reason in the log to distinguish an out-of-range value from an unknown test, invalid reading, or incorrect unit. If you change the limits file, update the rules in the imported JavaScript node as well.
