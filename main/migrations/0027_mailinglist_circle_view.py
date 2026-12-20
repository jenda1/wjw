from django.db import migrations

CREATE_VIEW_SQL = """
-- Příjemci pro aliasy kruh.<jmeno.kruhu>@... - aktuálně platní členové kruhu
-- (main_circlemembership) s aktivním profilem. Sloupec mailing_list = main_circle.mailing_list
-- (lokální část adresy); kruhy bez mailing_listu (NULL/'') ve view nejsou. Stejně jako info@ (main/migrations/0022) ho exim ACL nekontroluje
-- proti main_mailinglist_members - psát do kruhu smí kdokoliv, i nečlenové spolku.
CREATE VIEW main_mailinglist_circle AS
SELECT DISTINCT c.mailing_list AS mailing_list, au.email AS email
FROM main_circle c
JOIN main_circlemembership cm ON cm.circle_id = c.id
JOIN main_profile p ON p.id = cm.profile_id
JOIN auth_user au ON au.id = p.user_id
WHERE p.status = 'AC' AND au.email <> '' AND c.mailing_list IS NOT NULL AND c.mailing_list <> ''
  AND (cm.valid_until IS NULL OR cm.valid_until >= CURRENT_DATE);
"""

DROP_VIEW_SQL = """
DROP VIEW main_mailinglist_circle;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0026_circle_mailing_list'),
    ]

    operations = [
        migrations.RunSQL(sql=CREATE_VIEW_SQL, reverse_sql=DROP_VIEW_SQL),
    ]
