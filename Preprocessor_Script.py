import argparse
import csv
from datetime import datetime, timezone
import json
from math import isfinite
import os
from pathlib import Path
from statistics import mean
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4


HERE = Path(__file__).resolve().parent
TESTS = {
    'A': ('V_CORE_STABILITY', mean),
    'B': ('RF_TX_PWR_433', mean),
    'C': ('V_RIPPLE_MAX', max),
}


def process_single_test(line, source, measured_column='Measured_Value'):
    test_code, reduce = TESTS[line]
    with (HERE / 'qc_standards_v1.0.json').open(encoding='utf-8') as file:
        rule = json.load(file)['Validation_Rules'][test_code]

    with source.open(encoding='utf-8-sig', newline='') as file:
        rows = csv.DictReader(file)
        if measured_column not in (rows.fieldnames or []):
            raise ValueError(f'{source.name} is missing {measured_column!r}')
        readings = []
        for row_number, row in enumerate(rows, start=2):
            try:
                value = float(row[measured_column])
            except (TypeError, ValueError) as error:
                raise ValueError(f'Invalid measurement on CSV row {row_number}') from error
            if not isfinite(value):
                raise ValueError(f'Measurement on CSV row {row_number} must be finite')
            readings.append(value)

    if not readings:
        raise ValueError(f'{source.name} contains no measurements')
    return {
        'Line_ID': f'Line_{line}',
        'DUT_SN': f'AUTO-{line}-{uuid4().hex[:12]}',
        'Test_Code': test_code,
        'Measured_Value': reduce(readings),
        'Unit': rule['Unit'],
        'Test_Time': datetime.now(timezone.utc).isoformat(),
    }


def main():
    parser = argparse.ArgumentParser(description='Prepare an electronics QC measurement.')
    parser.add_argument('--line', choices=TESTS, default='B')
    parser.add_argument('--csv', type=Path, help='Input instrument CSV. Defaults to the bundled file for the line.')
    parser.add_argument('--send', action='store_true', help='POST the payload to the configured n8n webhook.')
    args = parser.parse_args()
    source = args.csv or HERE / f'instrument_output_line_{args.line}.csv'

    try:
        payload = process_single_test(args.line, source)
        if args.send:
            url = os.environ.get('N8N_WEBHOOK_URL', '')
            target = urlsplit(url)
            if target.scheme not in ('http', 'https') or not target.netloc:
                parser.error('Set N8N_WEBHOOK_URL to your n8n webhook before using --send.')
            headers = {'Content-Type': 'application/json'}
            if auth := os.environ.get('N8N_QC_SECRET'):
                headers['X-QC-Secret'] = auth
            request = Request(url, data=json.dumps(payload).encode(), headers=headers, method='POST')
            with urlopen(request, timeout=15) as response:
                print(f'n8n accepted the payload (HTTP {response.status}).')
        else:
            print(json.dumps(payload, indent=2))
    except (OSError, ValueError, URLError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
