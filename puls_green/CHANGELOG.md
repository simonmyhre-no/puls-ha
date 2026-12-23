# 1.6.2
- Åpne posisjoner over handelsloggen viser verdi og resultat siden åpning. Trykk for kurser, porteføljeandel og anslått resultat etter begge gebyrer. Gamle kurser og ventende lukkinger merkes.
- Utvid en posisjon for holdetid, siste vurdering, stoppnivå, gevinstsikring og kursgraf. Grafen starter ved første tilgjengelige måling fra 1.6.2 og lagres kun lokalt.
- Se kontantgrense og signalstatuser samt nettoresultat og treffprosent for fullførte handler i loggen. Ingen endringer i handelsreglene.

# 1.6.1
- Nye kryptoinnganger krever bekreftelse fra både bud og tilbud, samt akseptabel spread nå og over tid. Markedsradaren viser typisk spread og årsaken til at Puls venter.
- Første oppgradering krever omtrent to timer med nye femminuttersmålinger for kryptoinnganger. Eksisterende posisjoner, kontanter, historikk og sammenligning beholdes. Stopp og pause for krypto virker også under oppvarming.
- Nye stopp- og sikringssignaler fra dagskurser utføres først ved en senere gyldig kurs. Årsaken vises i radaren og loggen. Tidligere frister reduserer risikoen for bruk av en allerede fastsatt kurs.
- Ved valutafeil kan norske verdipapirer fortsatt oppdateres. Amerikanske papirer venter ved manglende USD/NOK. SQLite-tilkoblinger lukkes etter hver transaksjon.

# 1.6.0
- Trend, Rekyl, Utbrudd og Momentum deler hovedporteføljen. Størrelsen på nye handler tilpasses gradvis etter realiserte resultater.
- Sammenlign med den opprinnelige trendstrategien fra oppdateringstidspunktet. Se nettoavkastning, kapitalbruk, handler, gebyrer, største fall og andel av oppgangen.
- Handelsloggen viser strategiens plan. Eksisterende posisjoner, historikk og kostnadsgrenser beholdes ved vanlig oppdatering. Ingen nye API-kall eller nøkler.

# 1.5.1
- Handelsloggen ligger over Markedsradar. Trykk på en hendelse for å se årsak, plan og gebyrer.
- Avsluttede handler viser resultat etter begge gebyrer når åpningen finnes i loggen. Ingen endring i handelsregler eller lagrede data.

# 1.5.0
- Markedsradar med inntil 27 instrumenter og felles simulert kapital. Krypto og fire valutapar kan brukes uten ny nøkkel.
- Valgfri eodhd_token for daglige aksje- og fondskurser. Se Dokumentasjon før aktivering.
- Vern mot gamle kurser og høy systembelastning. Samme historikk og kryptoreferanse. Pause kan ta flere dager for dagsmarkeder.

# 1.4.0
- Valgfri eksport til privat puls-data med lokal kø, automatisk nytt forsøk og status på dashboardet.
- Synkronisering er av som standard. Se Dokumentasjon for oppsett. Ingen endring i handelsreglene.

# 1.3.0
- Bredere oversikt, periodevalg for grafen og utvidbare markedsrader. Ingen endringer i simuleringen.


# 1.2.1
- Lokal måling av CPU, minne og disk med inntil 24 timers oversikt.
- Redusert arbeid ved vedvarende belastning. Ingen nye tilganger.

# 1.2.0
- Simulerte shortposisjoner, variabel posisjonsstørrelse og automatisk klassifisering av markedet.
- Separat historisk valutamodell for USD/NOK og EUR/NOK.
- Eksisterende portefølje videreføres. Nye regler gjelder også åpne posisjoner.

# 1.1.0
- Første versjon for installasjon fra GitHub.
- Import av lokal Puls 1.0-simulering ved første oppstart.
- Beholder handelsreglene fra 1.0.
