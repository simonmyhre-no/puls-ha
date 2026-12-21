# Puls 1.6.1

Simulering uten meglerkonto. Firi leverer kjøps- og salgskurser hvert minutt. Gebyret i innstillingene (fee_percent, standard 0,7 %) er en antakelse per handel. Ingen ekte ordre, lånemulighet, lånekostnad, sikkerhetskrav, skatt, ordredybde eller forsinkelse modelleres. Spread inngår. Short åpnes til bud og lukkes til tilbud med en reserve lik nominelt beløp. Gevinst og tap beregnes lineært. Reserven gir ingen garanti mot større tap.

## Oppgradering og kryptokurser

Ved vanlig oppdatering fra 1.6.0 videreføres saldo, historikk, strategitall, åpne posisjoner og sammenligning. Den gamle historikken inneholder bare midtkurser for femminuttersmålingene. Derfor må hvert kryptopar først få 24 sammenhengende målinger med både bud og tilbud. Det tar normalt ca. to timer. Vanlige omstarter bevarer målingene. Ved over tre minutters opphold i hele kryptostrømmen starter innsamlingen på nytt. Manglende par i en femminuttersmåling bryter dette parets serie.

Puls vurderer nye kryptoinnganger kun når en ny femminuttersmåling registreres. Åpne posisjoner har fortsatt løpende tapsstopp, gevinstsikring og pause ved gyldig kurs. Følgende gjelder i begge porteføljer.

- Spread beregnes som 1 minus bud delt på tilbud. Både nåverdien og medianen av de 24 målingene må være under 3,5 % for kjøp eller 2 % for short. Medianen vises som typisk spread i radaren.
- Begge priser må ha beveget seg i signalets retning fra målingen tre intervaller tilbake for Trend, ett for Rekyl og fire for Utbrudd og Momentum. Uendret pris på én side er ikke nok. Et prisgap som krymper på bare én side kan ellers feilaktig se ut som en trend.
- Dette er et filter for nye posisjoner. Det kan også avvise lønnsomme handler. Kursene gir ingen garanti for at det er nok volum til å handle.

## Markedsradar og felles portefølje

Vanlig oppdatering beholder simuleringen og GitHub-oppsettet. Alle instrumenter deler kontanter, resultat, dagsgrense og tapsstopp. Maksimal samlet ramme ved inngang er 90 % av porteføljen beregnet med inngangsverdier. Kjøp og behold er fortsatt den opprinnelige referansen med lik fordeling i BTC, ETH og SOL. Den illustrerer et alternativ med en annen risikoprofil.

| Gruppe | Instrumenter | Kilde |
|---|---|---|
| Krypto | BTC, ETH, SOL, XRP, ADA, LINK, AVAX | Firi, gyldige NOK-par med kjøps- og salgskurs |
| Valuta | USD/NOK, EUR/NOK, EUR/USD, GBP/USD | Norges Bank, daglige midtkurser og beregnede krysskurser |
| Aksjer | NVDA, TSLA, AAPL, MSFT, AMZN, EQNR, DNB, KOG, AKRBP | EODHD |
| Indeksfond | QQQ, SPY, DAX, OBXD | EODHD |
| Råvarefond | GLD, SLV, USO | EODHD |

Krypto og valuta krever ingen ny nøkkel. Legg en egen [EODHD-nøkkel](https://eodhd.com/) i det valgfrie feltet eodhd_token under Konfigurasjon og start appen på nytt for aksjer og fond. Behold github_owner og github_token. Kontroller dekning og at avtalen tillater egen lagring i ditt private arkiv. Ikke del nøkkelen. Ingen bestillinger eller abonnement opprettes av Puls.

Puls forsøker å hente 16 justerte dagssluttserier ved første oppsett og deretter tirsdag til lørdag etter 05 UTC, maks ett forsøk per symbol per UTC-dato også ved omstart. Ved feil i Norges Bank-kilden utsettes USD-baserte forespørsler uten å bruke EODHD-kvote når USD/NOK mangler. Norske verdipapirer kan fremdeles hentes. Ved feil eller tom kvote kan det derfor ta til neste innhenting før kursene vises. Andre brukere av samme API-kvote kan påvirke dette. Ved manglende kurs vises dette i radaren. Ikke fjern nøkkelen mens slike posisjoner er åpne. Bruk Pause og vent på gyldige sluttkurser for å lukke dem først.

Dagsmarkedene bruker 24 observasjoner inkludert tilgjengelig historikk. Kun fremtidige simuleringer påvirker kapitalen. Signal fra en sluttkurs eller valutafiksing kan først brukes ved en senere observasjon, med konservativ tidsgrense for samme dag. Et nytt dagsbasert stoppsignal, også ved porteføljestopp, kan ikke utføres til kursen som utløste det. Avtalt lukking utføres på første nye, gyldige observasjon fra og med tidligste tillatte kursdato. Fra kl. 14 for valuta, kl. 13 for Oslo og kl. 18 for USA (alle i norsk tid) er tidligste dato neste kalenderdag. Dette er forsiktige tidsgrenser uten full børskalender. Mens en posisjon venter på lukking, holdes nye innganger tilbake. Kontanter og risikoramme vurderes ved behandling av kursen, som kan være senere enn selve noteringen. Ved opphold brukes neste tilgjengelige kurs, signaler over fem kalenderdager forkastes. Fond følger egne kurser og kan avvike fra indeks, metall eller olje. USD-noterte verdipapirer omregnes med seneste tilgjengelige USD/NOK på eller før kursdatoen. For EUR/USD og GBP/USD simuleres prosentbevegelsen på et kronebeløp uten ekstra valutaeksponering. Kostnader per side er antatt 0,10 % på valuta og 0,25 % på aksjer og fond, inkludert antatt spread. Minstekurtasje, faktiske vekslingstillegg og intradagsforløp modelleres ikke. Delandeler tillates. Den separate valutahistorikken er fortsatt bare en kontroll.

Poeng fra 0 til 100 beregnes som 100 ganger netto kursbevegelse i absoluttverdi delt på samlet tilbakelagt kursvei, multiplisert med overskytende avkastning etter kostnader delt på den samme avkastningen pluss ett prosentpoeng. Poeng er et sorteringsmål, ingen sannsynlighet. Kun kandidater som kan fylles i samme runde konkurrerer direkte, med poengene fra signalet. Kapital reserveres ikke til ventende signaler. Tidshorisontene er ulike.

Ved redusert drift utsettes nye innganger utenfor BTC, ETH og SOL og innhenting av sluttkurser for verdipapirer uten posisjoner. Åpne posisjoner følges så langt kildene tillater det. Uten gyldig kurs for en åpen posisjon fryses nye innganger når kursen markeres som manglende eller foreldet. Verdsettingen beholder forrige kurs. Pause og tapstopp lukker først ved neste tilgjengelige gyldige pris, som kan komme flere dager senere. Dagsmarkeder kan gå gjennom tapsgrensene mellom målinger.

## Sammenligning fra oppdateringen

Ved første kursrunde uten en eksisterende sammenligning kopierer Puls eksisterende kontanter, posisjoner, ventende ordrer og tapsgrenser til en separat simulering med Trend alene. Fra 1.6.1 gjelder de nye kontrollene også for Trend. Endringstidspunktet vises ved sammenligningen. Eldre resultater omberegnes ikke. Den bruker samme kurser, pauseknapp og gebyrsatser. Begge porteføljer har egne risikogrenser og kan stoppe uavhengig. De deler ingen penger. Grafen viser fortsatt den opprinnelige simuleringen mot kjøp og behold.

Tabellen under Markedsradar starter på nytt ved oppgradering fra 1.5 eller manuell import. Vanlig omstart bevarer begge simuleringer. Netto inkluderer åpne posisjoner og påløpte gebyrer. Snitt i bruk er tidsvektet, med maks to minutter per intervall. Oppgang fanget deler summen av porteføljens dagsavkastninger på summen for kryptoreferansen på positive referansedager, fra første hele Oslo-dag. Den kan være negativ eller over 100 %. Manglende kurser og driftsavbrudd kan påvirke tallene. Synkronisering inkluderer comparison og results. Referansens enkelttransaksjoner sendes ikke.

## Flere strategier

Alle signaler beregnes fra inntil 24 målinger. Nye strategier krever alle 24, normal drift og et marked som ikke er klassifisert som urolig. De følger samme sperrer for spread, tap, pause og hviletid. Et dagssignal kan kun handles på en senere kurs. Krypto handles på gjeldende bud eller tilbud.

- Rekyl ser etter en vending på over 0,1 % mot snittet av de første 21 målingene. Avstanden må overstige 1 %, 1,5 ganger kostnaden og 1,5 standardavvik relativt til snittet. Avslutning ved retur til snittet.
- Utbrudd krever en ny topp eller bunn med mer enn 0,2 % margin og en fireintervallsbevegelse over både 1,2 % og 1,5 ganger kostnaden. Avslutning ved kryssing av åttemålingerssnittet.
- Momentum krever fire intervaller samme vei og samlet bevegelse over både 0,8 % og 1,25 ganger kostnaden. Avslutning når siste tre intervaller samlet mister retningen.

Ved overlapp velges høyeste størrelsesfaktor. Ved likhet prioriteres Trend, Rekyl, Utbrudd, Momentum i den rekkefølgen. Én posisjon per instrument. De tre nye strategiene starter med 10 % for lang og 5 % for short før risikoreduksjoner. Fra ti avsluttede handler per strategi justeres størrelsen og prioriteten med ti ganger gjennomsnittlig nettoavkastning på siste 20 avsluttede handler, begrenset til ±25 %. En snittgevinst på 1 % gir dermed 10 % større ramme. Maksimalt 30 % lang og 15 % short per inngang. Handler åpnet før oppgraderingen teller ikke i tilpasningen. Flere handler kan øke kostnadene og forverre resultatet.

## Trend og felles risikogrenser

24 femminuttersmålinger for krypto eller 24 dagsmålinger for de andre markedene. Siste seks sammenlignes med alle 24. Avviket må være minst 0,5 % og minst 1,5 ganger standardavviket i periodenes avkastning. Nettobevegelsen må ha samme retning og utgjøre minst 35 % av samlet absolutt bevegelse. Ved volatilitet over 2,5 % eller siste sprang over 5 % klassifiseres markedet som urolig. Da lukkes posisjonen, som ved sidelengs marked eller trendskifte.

For ny inngang må siste tre intervaller samlet bekrefte retningen og nettobevegelsen overstige spread pluss to gebyrer. Det er en historisk terskel, ingen prognose. Maks spread er 3,5 % for lang og 2 % for short. Normalt avsettes 15 % for lang og 7,5 % for short. Dobling ved over 65 % retningsandel og bevegelse over både 2,2 % og to ganger kostnadsanslaget. Halvering ved volatilitet over 0,6 % og igjen ved minst 10 % fall fra porteføljetoppen. Samlet inngangsramme 90 %. Ingen økning i åpne posisjoner.

Stopp ved ugunstig kursbevegelse på 5 % for lang eller 3,5 % for short. Etter 4 % gunstig kursbevegelse lukkes posisjonen ved to prosentpoeng tilbakegang. Én times hvile. 5 % dagstap stanser til neste Oslo-dag, 25 % tap fra start avslutter simuleringen. Ved manglende oppdatering skjer ingen handel. Etter tre minutters brudd samles trenddata på nytt. Grenser kan overskrides.

## Separat valutamodell

Norges Banks indikative dagskurser for USD og EUR i NOK hentes normalt hver time, med nytt forsøk etter 15 minutter ved valutafeil. Hvert par testes separat med 120 observasjoner, 24 til oppvarming. Trendregelen bruker dagsdata. Neste midtkurs brukes for simulert inngang eller utgang. Kostnad er antatt 0,10 % hver vei. Ingen finansiering, intradagstopp eller porteføljegrenser. Lukking ved trendbrudd eller sluttdato. Sammenligningen investerer 100 % ved første mulige inngang og bruker samme kostnader. Risikoen er dermed forskjellig. Ingen valutatest inngår i de 5 000 kronene.

Kilde: [Norges Bank](https://www.norges-bank.no/tema/statistikk/Valutakurser/). Historiske resultater er ingen garanti for fremtidig avkastning.

## Lokal belastningsmåling fra 1.2.1

Hvert minutt leser Puls CPU fra /proc/stat og tilgjengelig RAM fra /proc/meminfo slik de er synlige i appen. Det er ikke en direkte måling av Home Assistant Core. Prosessmålingene viser Puls sin CPU-tid som prosent av én kjerne og resident minne. Disk viser ledig plass på filsystemet for /data. Manglende målinger vises som strek. Målingene beholdes kun i minnet i opptil 24 timer og tømmes ved omstart. Overganger logges lokalt, uten pushvarsler eller ekstern rapportering.

Tre målinger på rad over en grense utsetter valutatesten og senker oppdateringsfrekvensen når det ikke er åpne posisjoner. Intervallene blir da 120, 120 og 60 sekunder for å beholde femminuttsmålingene. Det kan føre til senere innganger. Ingen posisjoner lukkes på grunn av belastning alene. Fem målinger i normalområdet for utløste grenser gjenoppretter vanlig drift.

| Måling | Redusert drift | Normal igjen |
|---|---:|---:|
| System-CPU | ≥85 % | ≤70 % |
| Tilgjengelig RAM | ≤400 MiB | ≥600 MiB |
| Puls-CPU | ≥10 % | ≤5 % |
| Puls-minne | ≥128 MiB | ≤96 MiB |
| Ledig disk | ≤1 GiB | ≥1,5 GiB |

Dette er forsiktige innstillinger for Puls, ingen garanti eller harde ressursgrenser. Appen kan ikke overvåke systemet hvis den selv stopper.

## Valgfri synkronisering i 1.4.0

La begge GitHub-feltene stå tomme for lokal drift. For å aktivere eksport må du ha et eget privat GitHub-repo som heter puls-data, med main som standardgren og en første commit (f.eks. README). Ikke legg nøkler eller sikkerhetskopier i repoet.

1. Lag et [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new) for kun puls-data. Velg Contents → Read and write og behold Metadata → Read. Sett utløpsdato og forny før den utløper.
2. Under Konfigurasjon i Puls skriver du GitHub-brukernavnet i github_owner og nøkkelen i github_token. Lagre og start appen på nytt. Nøkkelen ligger i appinnstillingene på Home Assistant. Beskytt sikkerhetskopier og del aldri nøkkelen eller innstillingene.
3. Sjekk Synkronisering og filen latest.json etter første gyldige kurs. For å slå av, tøm begge feltene og start på nytt. Eksisterende arkiv, historikk på GitHub og lokal kø beholdes. Tilbakekall nøkkelen på GitHub når den ikke skal brukes igjen.

Hver kursrunde legges i lokal kø med kurser, signaler, posisjoner, risiko, gebyrer, nye handler, valutaresultater, systemmålinger og generell kursfeil. Første eksport inkluderer tilgjengelig kurvehistorikk, målepunkter og inntil 100 eksisterende handler. Eldre slettede data kan ikke rekonstrueres. Ingen appinnstillinger, rå logger eller Home Assistant-tilgang sendes.

Omtrent hvert kvarter lagres en JSON-liste i archive/ÅÅÅÅ/MM/DD/ (UTC) og siste måling i latest.json. Tidspunkter er Unix-sekunder. at er måletid og ts siste gyldige kurs. price er [salgskurs, kjøpskurs], hist er [tid, verdi, kjøp og behold], trades er nye [tid, marked, handling, beløp, gebyr, årsak], nyeste først. Bruk count og start for å skille handler og simuleringer. Ved nettfeil kan arkiver overlappe etter nye forsøk. Ved analyse fjernes duplikater med start og at. Kontroller archived_until og dropped før du tolker historikken.

Eksport går i egen tråd og utsettes ved redusert drift. Feil gir nytt forsøk etter fem minutter. Køen rommer 10 080 målinger (omtrent én uke) før eldste slettes. Ved etterslep sendes opptil 60 målinger per minutt. Køen er knyttet til eier og etter tilkobling til repoets ID. Hold repoet privat. Å gjøre det offentlig eksponerer også tidligere data. Appen sjekker synlighet før skriving, men kan ikke hindre senere endringer i GitHub. Bruk bare én installasjon per datarepo.

Eksporten fra 1.5.1 var også merket 1.5.0. Fra 1.6.1 viser comparison.guardSince når de nye kurskravene startet. Rå femminuttersserier for bud og tilbud beholdes lokalt. I arkivet fra 1.5.0 betyr carry at de oppførte feltene kopieres fra forrige rekonstruerte måling i samme fil. Første måling og latest.json står på egne ben. price har to identiske verdier for dagskurser. Kostnader inngår separat. seen viser kursdato. ts gjelder siste Firi-oppdatering.
