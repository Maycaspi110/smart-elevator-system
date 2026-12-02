# חלק ה-ESP32

אלגוריתם ההקצאה רץ על ESP32 (לוח קטן עם WiFi שמתכנתים ב-MicroPython). הסימולטור במחשב שולח לו כל בקשה (מקומה, לקומה, ומה המעליות עושות), והלוח עונה באיזו מעלית להשתמש.

```
מחשב: simulation.py  --WiFi, שורת JSON להודעה-->  ESP32: server.py -> node.py -> allocation.py
                     <---------- המעלית שנבחרה -----
```

## הקבצים

| קובץ | איפה רץ | מה הוא עושה |
|---|---|---|
| `node.py` | לוח ומחשב | מקבל הודעה (מילון), מריץ את האלגוריתם ומחזיר מילון. אין בו רשת, ולכן קל לבדוק אותו |
| `server.py` | לוח ומחשב | שרת TCP קטן: הודעת JSON אחת בשורה נכנסת, שורה אחת יוצאת |
| `main.py` | לוח | מתחבר ל-WiFi שלך ומפעיל את השרת |
| `wifi_config.example.py` | לוח | מעתיקים ל-`wifi_config.py` וממלאים שם וסיסמה של ה-WiFi. אף פעם לא מעלים אותו ל-git |
| `wokwi_main.py` | סימולטור אונליין | הכול בקובץ אחד, נוצר על ידי `make_wokwi_file.py`. מדביקים אותו כ-`main.py` ב-Wokwi |
| `demo.py` | לוח או סימולטור אונליין | דמו בלי רשת: מדפיס את ההחלטות לכמה בקשות |
| `../simulator/esp_link.py` | מחשב | `RemoteAllocator`: הסימולציה משתמשת בו במקום באלגוריתם המקומי |

הלוח צריך גם שלושה קבצים מ-`simulator/`: `allocation.py`, `motion.py`, `route_planner.py`. אלה אותם קבצים שהמחשב משתמש בהם, ולכן הלוח מחליט בדיוק אותן החלטות.

## ההודעות (תוספת שלנו: בחוזה אין פורמט הודעות למכשיר)
```
מחשב -> לוח   {"type": "config", "algorithm": "lowest", "door_dwell_s": 3.0, "config": <SimulationConfig>}
לוח -> מחשב   {"type": "ok"}
מחשב -> לוח   {"type": "request", "states": [<ElevatorState>, ...], "request": <Request>}
לוח -> מחשב   {"type": "response", "request_id": "R1", "elevator_id": "E1"}
לוח -> מחשב   {"type": "error", "message": "..."}
```
ב-`states` נשלחים רק הדיווחים שהשתנו מאז הבקשה הקודמת, ולכן כל בקשה עולה הלוך-חזור אחד. התשובה היא `Response` של החוזה (בתוספת `type`).

## 1. לנסות עכשיו, בלי לוח (ESP32 מדומה על המחשב)
חלון טרמינל 1:
```
python esp32/server.py
```
חלון טרמינל 2:
```
python simulator/simulation.py --esp 127.0.0.1:8266
```
בסוף מודפס `Same result as on the PC: True`.

## 2. הסימולטור החינמי באינטרנט (בלי לוח)
Wokwi (https://wokwi.com) מדמה ESP32 בדפדפן. הוא רץ בענן, ולכן המחשב שלך לא יכול להתחבר אליו (חיבור כזה דורש מנוי בתשלום), אבל הוא מצוין להראות את האלגוריתם רץ על ESP32 עם MicroPython.
1. נכנסים ל-https://wokwi.com, בוחרים ESP32 ופרויקט MicroPython (למשל "MicroPython OLED Display" מהפרויקטים המומלצים).
2. פותחים את הקובץ `esp32/wokwi_main.py` מתיקיית הפרויקט (זה האלגוריתם והדמו בקובץ אחד), מעתיקים את כולו (`Ctrl+A`, `Ctrl+C`), ומדביקים בלשונית `main.py` ב-Wokwi במקום מה שיש שם.
3. לוחצים על כפתור ה-Play הירוק. בקונסולה שמתחת לקוד מודפסת ההחלטה לכל בקשה.
(אם משנים את האלגוריתם, מריצים `python esp32/make_wokwi_file.py` כדי לבנות מחדש את הקובץ.)

כך זה נראה כשהרצנו: החלון השחור בצד ימין למטה הוא הקונסולה של הלוח. כתוב בו MicroPython v1.21.0 על ESP32, וההחלטה לכל אחת מהבקשות (R1 ל-E2, R2 ל-E1, R3 ל-E2), זהה לזו במחשב.

![האלגוריתם רץ על ESP32 עם MicroPython בסימולטור Wokwi](../docs/images/wokwi-esp32-run.png)

## 3. ESP32 אמיתי (כשיהיה לוח)
1. מתקינים MicroPython על הלוח (https://micropython.org/download/ESP32_GENERIC/), וכלי להעתקת קבצים, למשל Thonny או `mpremote`.
2. מעתיקים את `wifi_config.example.py` ל-`wifi_config.py` וממלאים את ה-WiFi שלך.
3. מעתיקים ללוח: `main.py`, `wifi_config.py`, `node.py`, `server.py`, ומתוך `simulator/`: `allocation.py`, `motion.py`, `route_planner.py`.
4. מאפסים את הלוח. הוא מדפיס את הכתובת שלו, למשל `192.168.1.50`.
5. במחשב (על אותו WiFi): `python simulator/simulation.py --esp 192.168.1.50:8266`

## מה נבדק ומה לא
- **רץ על MicroPython:** הדמו (`wokwi_main.py`) רץ על MicroPython גרסה 1.21.0 בסימולטור Wokwi והחליט אותן החלטות כמו במחשב (R1 ל-E2, R2 ל-E1, R3 ל-E2).
- **נבדק אוטומטית:** ההודעות, השרת והלקוח בחיבור רשת אמיתי ללוח מדומה על המחשב, ושסימולציה שלמה נותנת בדיוק אותן שורות כמו כשהאלגוריתם רץ במחשב (`tests/test_esp.py`).
- **לא נבדק:** לוח פיזי, ושרת ה-WiFi (`main.py`, `server.py`) על MicroPython. אם משהו נכשל שם, החשודים הראשונים הם קובץ חסר, הגדרות ה-WiFi או זיכרון.
