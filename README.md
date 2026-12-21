# Puls for Home Assistant

Simuler handel med 5 000 virtuelle kroner i krypto og valuta, samt aksjer og fond med valgfri EODHD-nøkkel. Markedsradaren viser inntil 27 instrumenter avhengig av kursdekning. Ingen børsinnlogging eller ekte ordre.

[Legg til i Home Assistant](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fsimonmyhre-no%2Fpuls-ha)

Velg **Puls (GitHub)** i appbutikken. Installer, start og åpne nettgrensesnittet. Aktiver automatiske oppdateringer på appens infoside for å motta støttede oppdateringer. Home Assistant styrer tidspunktet. Nye versjoner kan kreve manuell godkjenning.

## Flytt fra lokal Puls 1.0

1. Installer den nye appen og åpne den. Vent med å velge startmetode.
2. Stopp den gamle appen fra infosiden i Home Assistant. Bruker du Pause i dashboardet, selges de virtuelle posisjonene. Slå av automatisk oppstart for den gamle appen.
3. Gå til Innstillinger → System → Sikkerhetskopier. Lag en manuell sikkerhetskopi med bare den lokale Puls-appen. Last ned kopien fra Home Assistant til din egen maskin. Hold den privat.
4. Velg den nedlastede .tar-filen ved første oppstart i Puls (GitHub). Trykk **Importer og fortsett**. Alternativt kan du pakke ut arkivet, åpne local_puls_green.tar.gz og velge data/puls.json. Maksimal filstørrelse er 8 MB. Kontroller at gebyrsatsen i appinnstillingene er den samme som før.
5. Kontroller historikk og sist oppdatert. Ved mer enn tre minutters opphold samles trenddata på nytt. Ved feil kan du stoppe den nye og starte den gamle igjen. Behold sikkerhetskopien.

**Start med 5 000 kr** oppretter en ny simulering og lukker importmuligheten. Senere oppgraderinger i samme installasjon bruker dataene videre.

[Strategi og begrensninger](puls_green/DOCS.md) · Kjør testene med Python 3.11+ og kommandoen `python -m unittest` fra repoets rot. Kjør også `node test_comparison.cjs` og `node test_log.cjs`.
