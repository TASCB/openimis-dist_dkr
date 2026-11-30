"""Seed bulk account checks (Verification -> Bulk Check (CSV)) to look at the table layout. LOCAL dev only.

Eight jobs in every state (not sent, waiting for TIPS, done with each answer), file names with and without
spaces. Nothing is sent: no GePG/TIPS items are created. Jobs are tagged created_by_user_id = 'seed_ui'.

    create: cd openimis-be_py/openIMIS && SEED_APPLY=1 ../venv/bin/python manage.py shell < ../../scripts/demo/seed_account_check_ui.py
    undo:   cd openimis-be_py/openIMIS && SEED_UNDO=1 ../venv/bin/python manage.py shell < ../../scripts/demo/seed_account_check_ui.py
"""
import os
import random
from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone

from tasaf_payment.models import AccountCheckJob, AccountCheckRow

TAG = 'seed_ui'
DB = os.environ.get('SEED_DB', 'IMIS')
APPLY = os.environ.get('SEED_APPLY') == '1'
UNDO = os.environ.get('SEED_UNDO') == '1'

assert connection.settings_dict['NAME'] == DB, f"refusing: connected to {connection.settings_dict['NAME']}, expected {DB}"

# (file name, uploaded by, status, channel, hours ago, {result: count})
JOBS = [
    ('bank_check_01_of_07_NMB.csv', 'Admin', 'VALIDATED', '', 0, {'WAITING': 25, 'INVALID': 2}),
    ('BANKS_BRT_NOV_2026.csv', 'Admin', 'DONE', 'GEPG', 93,
     {'VERIFIED': 9, 'NAME_MISMATCH': 4, 'NOT_FOUND': 3, 'DORMANT': 1, 'INVALID': 2}),
    ('NMO_BRT_NOV_2026.csv', 'Admin', 'DONE', 'GEPG', 94, {'VERIFIED': 24, 'REVIEW': 6, 'NOT_FOUND': 10}),
    ('BANKS_BRT_26_NOV_2026 (1).csv', 'Admin', 'DONE', 'GEPG', 94, {'VERIFIED': 7, 'NAME_MISMATCH': 11}),
    ('NMO_BRT_26_NOV_2026.csv', 'Admin', 'DONE', 'GEPG', 95, {'VERIFIED': 30, 'PROVIDER_ERROR': 5, 'NO_ANSWER': 3}),
    ('MNO_TIGOPESA_3.csv', 'Admin', 'SENT', 'TIPS', 122, {'WAITING': 30}),
    ('MNO_TIGOPESA_1.csv', 'Admin', 'VALIDATED', '', 123, {'WAITING': 50}),
    ('CRDB_accounts_check_December_2026_Kigoma_Kasulu_DC_second_attempt.csv', 'Amen', 'SENT', 'GEPG', 2,
     {'VERIFIED': 12, 'NOT_FOUND': 2, 'WAITING': 16}),
]
FSPS = [('NMB', 'NMB', 'BANK'), ('CRDB', 'CRDB', 'BANK'), ('NBC', 'NBC', 'BANK'), ('TIGOPESA', 'TIGOPESA', 'MOBILE')]
NAMES = ['REHEMA MUMBE KANDIA', 'IDDI MANKA MAAMA', 'EFRASIA EDES, KIMARIO', 'SHAMIRI HAMISI JUMBE',
         'HALIFA IBRAHIMU DANDA', 'MRISHO ATHUM, BAKARI', 'NASIO MEBAROLI MENG,ORI']
REASONS = {'NAME_MISMATCH': 'Name differs from the provider', 'NOT_FOUND': 'Account not found',
           'DORMANT': 'Account dormant', 'PROVIDER_ERROR': 'Provider could not be reached',
           'NO_ANSWER': 'No answer before expiry', 'REVIEW': 'Name partly matches'}

seeded = AccountCheckJob.objects.filter(created_by_user_id=TAG)
print(f"DB {connection.settings_dict['NAME']}: {seeded.count()} seeded job(s) present")

if UNDO:
    n = seeded.count()
    seeded.delete()
    print(f"removed {n} job(s) and their rows")
elif APPLY:
    rnd = random.Random(1130)
    now = timezone.now()
    with transaction.atomic():
        seeded.delete()
        for file_name, user, status, channel, hours, results in JOBS:
            rows = [r for r, n in results.items() for _ in range(n)]
            invalid = results.get('INVALID', 0)
            job = AccountCheckJob.objects.create(
                file_name=file_name, created_by=user, created_by_user_id=TAG, status=status, channel=channel,
                row_count=len(rows), valid_count=len(rows) - invalid)
            created = now - timedelta(hours=hours)
            AccountCheckJob.objects.filter(pk=job.pk).update(
                created_at=created,
                sent_at=created + timedelta(minutes=2) if status in ('SENT', 'DONE') else None,
                finished_at=created + timedelta(minutes=40) if status == 'DONE' else None)
            objs = []
            for i, result in enumerate(rows, start=1):
                fsp, code, kind = FSPS[3] if 'TIGOPESA' in file_name or 'NMO' in file_name else rnd.choice(FSPS[:3])
                answered = result not in ('WAITING', 'INVALID')
                name = rnd.choice(NAMES)
                objs.append(AccountCheckRow(
                    job=job, row_number=i, hhid=f"0101{rnd.randint(10**9, 10**10 - 1)}", name=name,
                    account_number=(f"2557{rnd.randint(10**7, 10**8 - 1)}" if kind == 'MOBILE'
                                    else str(rnd.randint(10**10, 10**11 - 1))),
                    fsp=fsp, fsp_code=code, fsp_type=kind,
                    problem='Account number is not valid for this FSP' if result == 'INVALID' else '',
                    result=result, provider_name=name if result == 'VERIFIED' else '',
                    match_score=100 if result == 'VERIFIED' else (60 if result == 'REVIEW' else None),
                    reason=REASONS.get(result, ''),
                    answered_at=created + timedelta(minutes=30) if answered else None))
            AccountCheckRow.objects.bulk_create(objs)
            print(f"  {status:<9} {channel or '-':<4} {len(rows):>3} rows  {file_name}")
    print(f"created {len(JOBS)} job(s)")
else:
    print("preview only: SEED_APPLY=1 to create, SEED_UNDO=1 to remove")
