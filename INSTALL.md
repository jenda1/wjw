# Install

```shell
pip install -e ".[dev,test]"
```


## Exim integration

- run as postgres user:

```sql
CREATE ROLE "Debian-exim" LOGIN;

GRANT CONNECT ON DATABASE wjw TO "Debian-exim";
GRANT USAGE ON SCHEMA public TO "Debian-exim";

GRANT SELECT ON main_mailinglist_members TO "Debian-exim";
GRANT SELECT ON main_mailinglist_vrmembers TO "Debian-exim";
GRANT SELECT ON main_mailinglist_class TO "Debian-exim";
GRANT SELECT ON main_mailinglist_admins TO "Debian-exim";
GRANT SELECT ON main_mailinglist_pokladnici TO "Debian-exim";
GRANT SELECT ON main_mailinglist_info TO "Debian-exim";
GRANT SELECT ON main_mailinglist_ucetni TO "Debian-exim";
GRANT SELECT ON main_mailinglist_circle TO "Debian-exim";
GRANT SELECT ON main_otherlistmembers TO "Debian-exim";

```

- config file for exim4:

```text
# /etc/exim4/conf.d/main/02_local_pgsql
pgsql_servers = (/var/run/postgresql/.s.PGSQL.5432)/wjw/Debian-exim/
```

```text
# /etc/exim4/local_mailinglist_senders.acl
#
# Pravidlo: na aliasy (vr@..., trida-X@...) smí psát jen členovi/rodiči, nebo
# e-mail ručně přidaný adminem do main.OtherListMembers pro právě tento alias
# (main_otherlistmembers, viz main/models.py) - typicky externí (nečlenský)
# dodavatel/kontakt, kterému admin povolil psát jen na konkrétní alias.
# info@ (předseda, místopředseda, hospodář/ka), ucetni@ (hospodář/ka) a
# kruhy kruh.<jmeno.kruhu>@ tu záměrně NEJSOU v local_parts deny - jsou to
# veřejné kontakty, smí na ně psát i nečlenové.

deny
  message = Na tuto adresu mohou psát jen členové spolku.\n\
Odesílali jste z adresy $sender_address - pokud by měla být vedena jako aktivní člen/ka spolku,\n\
zkontrolujte si to na https://spolek.waldorfjinonice.cz případně napište na info@spolek.waldorfjinonice.cz.
  log_message = mailinglist: odmitnut neznamy odesilatel $sender_address pro $local_part@$domain
  local_parts = vr : admins : pokladnici : \N^\d+[a-z]*$\N
  domains = SPOLEK_LIST_DOMAIN
  condition = ${lookup pgsql{\
      SELECT 1 FROM main_mailinglist_members WHERE lower(trim(email)) = lower(trim('${quote_pgsql:$sender_address}'))\
      UNION\
      SELECT 1 FROM main_otherlistmembers WHERE mailing_list = '${quote_pgsql:$local_part}'\
        AND lower(trim(email)) = lower(trim('${quote_pgsql:$sender_address}'))\
      LIMIT 1\
    }{no}{yes}}

defer
  message = Na tento mailing list jde z vaší adresy příliš mnoho zpráv, zkuste to prosím později.
  log_message = mailinglist: ratelimit prekrocen pro $sender_address na $local_part@$domain
  local_parts = vr : admins : pokladnici : info : ucetni : \N^\d+[a-z]*$\N : \N^kruh(\.[a-z0-9]+)+$\N
  domains = SPOLEK_LIST_DOMAIN
  ratelimit = 5 / 1h / strict / ${sender_address}:${local_part}
```

```text
# /etc/exim4/conf.d/main/03_local_check_rcpt_acl_include

CHECK_RCPT_LOCAL_ACL_FILE = /etc/exim4/local_mailinglist_senders.acl
```

```text
# /etc/exim4/conf.d/router/100_local_mailinglists

vr_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  local_parts = vr
  skip_syntax_errors
  data = ${lookup pgsql{SELECT email FROM main_mailinglist_vrmembers UNION SELECT email FROM main_otherlistmembers WHERE mailing_list = 'vr'}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"

admins_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  local_parts = admins
  skip_syntax_errors
  # main_mailinglist_admins view (main/migrations/0017) = jen is_superuser=True,
  # nezávisle na main.Profile.
  data = ${lookup pgsql{SELECT email FROM main_mailinglist_admins UNION SELECT email FROM main_otherlistmembers WHERE mailing_list = 'admins'}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"

pokladnici_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  local_parts = pokladnici
  skip_syntax_errors
  data = ${lookup pgsql{SELECT email FROM main_mailinglist_pokladnici UNION SELECT email FROM main_otherlistmembers WHERE mailing_list = 'pokladnici'}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"

info_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  local_parts = info
  skip_syntax_errors
  data = ${lookup pgsql{SELECT email FROM main_mailinglist_info UNION SELECT email FROM main_otherlistmembers WHERE mailing_list = 'info'}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"

ucetni_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  local_parts = ucetni
  skip_syntax_errors
  # main_mailinglist_ucetni view (main/migrations/0024) = jen SecretaryOfTheTreasury,
  # na rozdíl od pokladnici@ bez třídních pokladníků.
  data = ${lookup pgsql{SELECT email FROM main_mailinglist_ucetni UNION SELECT email FROM main_otherlistmembers WHERE mailing_list = 'ucetni'}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"

circle_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  # kruh.pravidel.hospodareni -> main_circle.mailing_list (main/migrations/0027).
  # Psát smí kdokoliv (viz ACL výše). Nedohledaný kruh -> fail (neexistující adresa).
  local_parts = \N^kruh(\.[a-z0-9]+)+$\N
  allow_fail
  skip_syntax_errors
  data = ${lookup pgsql{\
      SELECT email FROM main_mailinglist_circle \
      WHERE mailing_list = '${quote_pgsql:$local_part}'\
    }{$value}{:fail: neznamy kruh}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"

trida_mailinglist:
  driver = redirect
  domains = SPOLEK_LIST_DOMAIN
  # "2023a" -> school_class=2023 NEBO year=2023 (jen druhý existuje), variant='a';
  # "5" -> school_class=5, variant=NULL/prázdná.
  local_parts = \N^\d+[a-z]*$\N
  allow_fail
  skip_syntax_errors
  data = ${if match{$local_part}{\N^(\d+)([a-z]*)$\N}\
      {${lookup pgsql{\
          SELECT email FROM main_mailinglist_class \
          WHERE (school_class = $1 OR year = $1) \
          AND ( (variant IS NULL OR variant = '') AND '$2' = '' \
                OR lower(variant) = '$2' )\
          UNION \
          SELECT email FROM main_otherlistmembers WHERE mailing_list = '$1$2'\
        }}}\
      {:fail: neplatny format aliasu tridy}}
  errors_to = postmaster@$domain
  headers_remove = Sender:From:Reply-To
  headers_add = "Reply-To: ${address:$h_from:}\nFrom: ${address:$h_from:} (via $local_part mailing listu) <$local_part@$domain>"
```
