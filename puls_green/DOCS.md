# Puls 1.4

Simulering uten meglerkonto. Firi leverer kjøps- og salgskurser hvert minutt. Gebyret i innstillingene (fee_percent, standard 0,7 %) er en antakelse per handel. Ingen ekte ordre, lånemulighet, lånekostnad, sikkerhetskrav, skatt, ordredybde eller forsinkelse modelleres. Spread inngår. Short åpnes til bud og lukkes til tilbud med en reserve lik nominelt beløp. Gevinst og tap beregnes lineært. Reserven gir ingen garanti mot større tap.

## Regler

24 femminuttersmålinger per instrument. Siste seks sammenlignes med alle 24. Avviket må være minst 0,5 % og minst 1,5 ganger standardavviket i periodenes avkastning. Nettobevegelsen må ha samme retning og utgjøre minst 35 % av samlet absolutt bevegelse. Ved volatilitet over 2,5 % eller siste sprang over 5 % klassifiseres markedet som urolig. Da lukkes posisjonen, som ved sidelengs marked eller trendskifte.

For ny inngang må siste tre intervaller samlet bekrefte retningen og nettobevegelsen overstige spread pluss to gebyrer. Det er en historisk terskel, ingen prognose. Maks spread er 3,5 % for lang og 2 % for short. Normalt avsettes 15 % for lang og 7,5 % for short. Dobling ved over 65 % retningsandel og bevegelse over både 2,2 % og to ganger kostnadsanslaget. Halvering ved volatilitet over 0,6 % og igjen ved minst 10 % fall fra porteføljetoppen. Samlet inngangsramme 90 %. Ingen økning i åpne posisjoner.

Stopp ved ugunstig kursbevegelse på 5 % for lang eller 3,5 % for short. Etter 4 % gunstig kursbevegelse lukkes posisjonen ved to prosentpoeng tilbakegang. Én times hvile. 5 % dagstap stanser til neste Oslo-dag, 25 % tap fra start avslutter simuleringen. Ved manglende oppdatering skjer ingen handel. Etter tre minutters brudd samles trenddata på nytt. Grenser kan overskrides.

## Separat valutamodell

Norges Banks indikative dagskurser for USD og EUR i NOK oppdateres hver sjette time. Hvert par testes separat med 120 observasjoner, 24 til oppvarming. Trendregelen bruker dagsdata. Neste midtkurs brukes for simulert inngang eller utgang. Kostnad er antatt 0,10 % hver vei. Ingen finansiering, intradagstopp eller porteføljegrenser. Lukking ved trendbrudd eller sluttdato. Sammenligningen investerer 100 % ved første mulige inngang og bruker samme kostnader. Risikoen er dermed forskjellig. Ingen valutatest inngår i de 5 000 kronene.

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
