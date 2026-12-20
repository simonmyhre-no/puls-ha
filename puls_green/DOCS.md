# Puls 1.2

Simulering uten meglerkonto. Firi leverer kjøps- og salgskurser hvert minutt. Gebyret i innstillingene (fee_percent, standard 0,7 %) er en antakelse per handel. Ingen ekte ordre, lånemulighet, lånekostnad, sikkerhetskrav, skatt, ordredybde eller forsinkelse modelleres. Spread inngår. Short åpnes til bud og lukkes til tilbud med en reserve lik nominelt beløp. Gevinst og tap beregnes lineært. Reserven gir ingen garanti mot større tap.

## Regler

24 femminuttersmålinger per instrument. Siste seks sammenlignes med alle 24. Avviket må være minst 0,5 % og minst 1,5 ganger standardavviket i periodenes avkastning. Nettobevegelsen må ha samme retning og utgjøre minst 35 % av samlet absolutt bevegelse. Ved volatilitet over 2,5 % eller siste sprang over 5 % klassifiseres markedet som urolig. Da lukkes posisjonen, som ved sidelengs marked eller trendskifte.

For ny inngang må siste tre intervaller samlet bekrefte retningen og nettobevegelsen overstige spread pluss to gebyrer. Det er en historisk terskel, ingen prognose. Maks spread er 3,5 % for lang og 2 % for short. Normalt avsettes 15 % for lang og 7,5 % for short. Dobling ved over 65 % retningsandel og bevegelse over både 2,2 % og to ganger kostnadsanslaget. Halvering ved volatilitet over 0,6 % og igjen ved minst 10 % fall fra porteføljetoppen. Samlet inngangsramme 90 %. Ingen økning i åpne posisjoner.

Stopp ved ugunstig kursbevegelse på 5 % for lang eller 3,5 % for short. Etter 4 % gunstig kursbevegelse lukkes posisjonen ved to prosentpoeng tilbakegang. Én times hvile. 5 % dagstap stanser til neste Oslo-dag, 25 % tap fra start avslutter simuleringen. Ved manglende oppdatering skjer ingen handel. Etter tre minutters brudd samles trenddata på nytt. Grenser kan overskrides.

## Separat valutamodell

Norges Banks indikative dagskurser for USD og EUR i NOK oppdateres hver sjette time. Hvert par testes separat med 120 observasjoner, 24 til oppvarming. Trendregelen bruker dagsdata. Neste midtkurs brukes for simulert inngang eller utgang. Kostnad er antatt 0,10 % hver vei. Ingen finansiering, intradagstopp eller porteføljegrenser. Lukking ved trendbrudd eller sluttdato. Sammenligningen investerer 100 % ved første mulige inngang og bruker samme kostnader. Risikoen er dermed forskjellig. Ingen valutatest inngår i de 5 000 kronene.

Kilde: [Norges Bank](https://www.norges-bank.no/tema/statistikk/Valutakurser/). Historiske resultater er ingen garanti for fremtidig avkastning.
