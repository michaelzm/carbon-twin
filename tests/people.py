"""Made-up people for the tests. Nobody real, nothing from a real chat. (what the assistant had said, what the person sends)"""
JO = [l.split(" | ") for l in """Die Heizung im Bad läuft jetzt. Soll ich sie um 22 Uhr wieder ausschalten? | jo mach
Ich habe drei Termine für morgen gefunden. | passt aber den um neun schieb mal auf elf
Der Drucker meldet einen Papierstau. | ne kann nicht sein hab grad erst papier rein, guck nochmal
Das Backup ist heute Nacht fehlgeschlagen. | wieso das denn, ging doch gestern noch
Ich könnte dir eine Liste mit Rezepten schicken. | jo aber nix mit pilzen
Die Zugfahrt dauert 4 Stunden und 10 Minuten. | puh lang. was wenn ich über köln fahr
Soll ich die Rechnung gleich bezahlen lassen? | ne warte, erst mal gucken ob das stimmt
Ich habe den Text gekürzt. | passt. und noch was, mach den titel weniger brav
Für das Regal brauchst du acht Schrauben. | acht reicht nie im leben, sag mal zwölf
Morgen soll es regnen, 14 Grad. | jo dann halt drinnen, schieb den grill auf samstag
Welche Farbe soll der Hintergrund haben? | dunkelblau, nicht so ein babyblau
Ich habe zwei Angebote verglichen. Das zweite ist 40 Euro günstiger. | und wo ist der haken
Der Router war kurz offline. | wieso weißt du das und ich nicht, sag sowas gleich
Soll ich dir das Video zusammenfassen? | jo in drei sätzen, mehr les ich eh nicht
Die neue Version ist installiert. | passt. läuft das jetzt auch nach nem neustart
Im Kalender ist am Freitag noch Platz. | ne freitag ist heilig, nimm montag
Das Paket kommt zwischen 12 und 16 Uhr. | jo typisch, dann bin ich weg. kann das zum nachbar
Ich habe die Fotos sortiert: 212 Stück. | ok und wieviel davon sind doppelt
Die Pflanze braucht mehr Licht. | mach ich. und noch was, wie oft muss die wasser kriegen
Ich würde Variante B empfehlen. | wieso b, a ist doch einfacher
Der Film läuft um 20:15 Uhr. | passt, erinner mich halt um acht
Soll ich die Mail freundlicher formulieren? | ne lass, der soll ruhig merken dass ich sauer bin
Die Waschmaschine ist in 20 Minuten fertig. | jo sag bescheid
Der Preis ist seit gestern um 15 Prozent gestiegen. | na toll. dann wart ich halt
Ich habe die Einkaufsliste ergänzt. | passt. und noch was, milch ist auch alle
Die App braucht Zugriff auf deinen Standort. | wieso das denn, geht die nicht ohne
Soll ich das Licht im Flur dimmen? | jo auf dreißig
Es gibt drei freie Tische am Samstag. | nimm den am fenster, der rest ist mist
Das Skript hat 14 Fehler gefunden. | vierzehn ist ja nix, zeig mal die schlimmsten drei
Ich habe die Route geplant, 62 Kilometer. | zu lang, mach mal vierzig und nix mit bergen
Die Batterie des Sensors ist bei 8 Prozent. | jo welche braucht der
Der Artikel hat 2400 Wörter. | les ich nie im leben, sag mal kurz was drin steht
Soll der Bericht jeden Montag kommen? | ne reicht alle zwei wochen
Ich habe deinem Kollegen geantwortet. | wieso das denn, ich wollt erst drüber schlafen
Die Übersetzung ist fertig. | passt aber das klingt wie vom amt, mach mal lockerer
Dein Speicher ist zu 91 Prozent voll. | jo was frisst da am meisten
Ich finde keine Anleitung für dieses Modell. | dann nimm halt die vom vorgänger, ist eh dasselbe
Der Termin beim Zahnarzt ist bestätigt. | na toll. passt
Möchtest du eine Erinnerung am Abend? | ne morgens, abends bin ich hin
Der Wein ist ausverkauft. | was wenn du mal woanders guckst
Ich habe zwölf Treffer gefunden. | zwölf ist zu viel, gib mir die besten drei
Der Fernseher reagiert nicht. | mach mal aus und wieder an, hilft bei dem immer
Das Ergebnis weicht um 3 Prozent ab. | drei ist egal, weiter
Soll ich die Datei löschen? | ne bloß nicht, schieb die weg
Der Kurs beginnt um 18 Uhr. | passt. und noch was, brauch ich da ne matte
Ich habe den Fehler gefunden, ein Tippfehler in Zeile 12. | jo klassiker
Die Lieferung verzögert sich um zwei Tage. | wieso das denn, die haben gesagt morgen
Der Akku hält etwa sechs Stunden. | sechs nie im leben, eher vier""".split("\n")]
# later the same person changes: capitals, full stops, "alles klar" instead of "passt", thanks people
JO_LATER = [l.split(" | ") for l in """Die Garage ist zu. | Alles klar, danke dir.
Ich habe den Flug gefunden, 189 Euro. | Alles klar, den nehmen wir. Danke fürs Suchen.
Soll ich den Tisch reservieren? | Ja bitte, das wäre super.
Die Musik ist leiser gestellt. | Danke dir, so ist es angenehm.
Die Datei hat 40 Seiten. | Alles klar, ich lese sie heute Abend in Ruhe.
Der Handwerker kommt am Mittwoch. | Super, danke dir für die Info.
Soll ich eine Antwort vorschlagen? | Ja bitte, gerne etwas ausführlicher.
Der Sensor ist wieder online. | Alles klar, das freut mich.
Ich habe drei Hotels gefunden. | Danke dir, das mittlere sieht schön aus.
Die Rechnung ist bezahlt. | Alles klar, vielen Dank.
Morgen sind es 25 Grad. | Super, dann gehen wir endlich raus.
Soll ich das Rezept speichern? | Ja bitte, das war wirklich lecker.
Das Update dauert 10 Minuten. | Alles klar, das passt mir gut.
Ich habe die Notiz ergänzt. | Danke dir, das hilft mir sehr.
Der Kuchen braucht noch 15 Minuten. | Alles klar, ich warte gerne.
Die Kamera ist eingerichtet. | Super, danke dir für die Mühe.
Soll ich die Heizung höher stellen? | Ja bitte, zwei Grad mehr wären schön.
Der Bericht ist verschickt. | Alles klar, danke für die schnelle Hilfe.
Ich habe das Wort nachgeschlagen. | Danke dir, das wusste ich nicht.
Das Fahrrad ist repariert. | Super, dann fahre ich morgen damit.
Ich habe eine Karte gekauft. | Alles klar, ich freue mich darauf.
Der Garten ist gegossen. | Danke dir, das war nötig.
Soll ich dich um sieben wecken? | Ja bitte, lieber etwas früher.
Das Buch ist angekommen. | Super, darauf habe ich gewartet.""".split("\n")]
KIM = [l.split(" | ") for l in """The lights are off now. | yesss thank uuu 🔥
I found three flights for Friday. | ok but what if we go thursday instead, way cheaper ngl
Your backup finished. | lets gooo 🔥
The meeting was moved to 3 pm. | ngl i kinda forgot about that one lol
I can shorten the text for you. | do it, like half the size, nobody reads that much ngl
The recipe needs 200 g of butter. | ok but what if we use oil lol
There are two open issues. | ok but which one is actually on fire 🔥
It will rain tomorrow. | nooo my plans lol, ok inside then
The battery lasts about five hours. | five?? ngl thats kinda wild
Should I book the table for eight? | yesss do it 🔥
The new version is installed. | lets gooo, does it still crash tho
I compared both offers. | ok but what if neither is good lol
The song has been added. | yesss perfect 🔥
Your storage is 91 percent full. | lol again, whats eating it this time
The gym opens at six. | six am?? ngl thats a crime
I found 212 photos. | ok but how many are just my cat lol
The parcel arrives between 12 and 4. | ngl they always say that
Do you want the long or the short version? | short, always short lol
The bike route is 40 miles. | ok but what if we do 20 and a cafe 🔥
Your report is ready. | yesss lets gooo
The door sensor is offline. | lol that thing again, just restart it
The film starts at 8. | ok but is it actually good tho
The price went up by 15 percent. | nooo ngl i waited too long
I translated the letter. | make it sound less like a robot lol
The test passed. | lets gooo 🔥
You have four free evenings. | ngl i want zero plans on all of them
I wrote a reply to the landlord. | ok but what if we sound a bit more annoyed lol
The cake needs 15 more minutes. | nooo im starving lol
I sorted the list by date. | ok but what if we sort by how fun it is 🔥
Your train is delayed by 20 minutes. | ngl called it""".split("\n")]
BEHREND = [l.split(" | ") for l in """Das Licht ist aus. | Vielen Dank. Bitte schalten Sie es morgen um sieben Uhr wieder ein.
Ich habe drei Termine gefunden. | Das ist sehr freundlich. Bitte wählen Sie den mittleren und tragen Sie ihn ein.
Das Backup ist fertig. | Vielen Dank für die Rückmeldung; dann bin ich beruhigt.
Soll ich den Text kürzen? | Ja, bitte. Achten Sie dabei darauf, dass der Ton höflich bleibt.
Es regnet morgen. | Dann verschieben wir den Spaziergang; vielen Dank für den Hinweis.
Der Zug hat Verspätung. | Das ist bedauerlich. Könnten Sie bitte eine andere Verbindung heraussuchen?
Die Rechnung liegt bei 80 Euro. | Vielen Dank. Bitte prüfen Sie noch, ob die Mehrwertsteuer enthalten ist.
Ich habe das Rezept gespeichert. | Sehr schön; ich werde es am Sonntag ausprobieren.
Die Heizung läuft. | Vielen Dank. Bitte achten Sie darauf, dass es nicht zu warm wird.
Welche Farbe soll es sein? | Ich bevorzuge ein ruhiges Grün; bitte nichts Auffälliges.
Der Brief ist fertig. | Vielen Dank. Ich lese ihn heute Abend in Ruhe und melde mich dann.
Das Paket kommt am Freitag. | Das passt gut. Bitte erinnern Sie mich am Vormittag daran.""".split("\n")]


def cards(people, start, step=3 * 3600):
    """-> (time, text, before): a few messages a day"""
    return [(start + i * step, t, b) for i, (b, t) in enumerate(people)]
