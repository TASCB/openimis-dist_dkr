"""Sidebar: Reports lists Grievance and Payments, each opening its tab of the Reports page.

    docker compose exec -T backend python manage.py shell < scripts/demo/set_reports_menu.py
"""
import json

from core.models import ModuleConfiguration

row = ModuleConfiguration.objects.get(module='fe-core', layer='fe')
config = json.loads(row.config)
menu = next((m for m in config['menus'] if m['id'] == 'ReportMainMenu'), None)
if menu is None:
    print('NOT FOUND: no ReportMainMenu in the fe-core menu config; nothing changed')
else:
    menu['submenus'] = [{'position': 1, 'id': 'grievance.reportsTab'}, {'position': 2, 'id': 'tasafPayment.reportsTab'}]
    row.config = json.dumps(config)
    row.save()
    json.loads(ModuleConfiguration.objects.get(pk=row.pk).config)
    print('DONE:', menu['name'], [s['id'] for s in menu['submenus']])
