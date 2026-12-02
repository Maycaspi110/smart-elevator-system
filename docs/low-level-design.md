# תכנון נמוך

הקבצים נמצאים ב-`simulator/` (הקוד והערות הקוד באנגלית, כמקובל). הנתונים שעוברים בין הרכיבים לפי [CONTRACT.md](CONTRACT.md).

## מחלקות עיקריות

```mermaid
classDiagram
    class Simulation {
        +run()
        +summary()
        +weights()
    }
    class Elevator {
        +add_request(passenger)
        +step(dt)
        +state()
        +queue()
        +go_park(floor)
        +start_sweep()
    }
    class Passenger
    class RoutePlanner {
        +order_stops(...)$
    }
    class Allocator {
        +update_state(state)
        +allocate(request)
    }
    class ElevatorModel
    class NearestElevator
    class LowestAddedTime
    class RoundRobin
    class LeastLoaded
    class RandomChoice
    class ShabbatAllocator
    class RemoteAllocator {
        +update_state(state)
        +allocate(request)
        +close()
    }
    class Node {
        +handle(message)
    }
    class RequestGenerator {
        +generate()
    }
    Simulation o-- Elevator
    Simulation --> Allocator : שואלת
    Simulation --> RemoteAllocator : או שואלת
    Elevator o-- Passenger
    Elevator ..> RoutePlanner
    Allocator o-- ElevatorModel
    Allocator ..> RoutePlanner
    Allocator <|-- NearestElevator
    Allocator <|-- LowestAddedTime
    Allocator <|-- RoundRobin
    Allocator <|-- LeastLoaded
    Allocator <|-- RandomChoice
    Allocator <|-- ShabbatAllocator
    RemoteAllocator ..> Node : WiFi
    Node o-- Allocator
    RequestGenerator ..> Simulation : requests.csv
```

## generator.py
`RequestGenerator(config)` יוצר את רשימת הבקשות לפי קובץ ההגדרות (ה-`seed`, הקומות והמעליות) ולפי `settings.py` (תקופות תנועה, קבוצות). `generate()` מחזיר רשימה ממוינת לפי זמן של בקשות `{request_id, time_s, src, dst}`, ו-`save_csv(requests, path)` כותבת אותן ל-`requests.csv` בפורמט החוזה. רק נסיעות שלפחות מעלית אחת משרתת נבחרות (כלל 6 בחוזה). אותו קובץ הגדרות עם אותו `seed` נותן תמיד אותן בקשות.

## motion.py (פונקציות)
| פונקציה | תפקיד |
|---|---|
| `travel_time(distance_floors, max_speed, acceleration)` | שניות לנסיעה שמתחילה ונגמרת בעמידה |
| `braking_start_time(distance_floors, max_speed, acceleration)` | כמה שניות אחרי היציאה מתחילה ההאטה |
| `distance_covered(elapsed, distance_floors, max_speed, acceleration)` | כמה קומות עברה המעלית אחרי `elapsed` שניות |

## route_planner.py
`RoutePlanner.order_stops(current_floor, direction, waiting, onboard)` מחזירה את קומות העצירה לפי סדר LOOK.
- `waiting`: רשימת `(src, dst)` של נוסעים שעוד לא נאספו
- `onboard`: רשימת קומות היעד של הנוסעים שכבר במעלית
- `direction`: `UP`, `DOWN` או `IDLE`

## passenger.py
`Passenger(request_id, time_s, src, dst, weight_kg, boarding_z)`: התצוגה של הסימולטור של נוסע. האלגוריתם לא רואה אותו.
`total_time()` מודדת מהקריאה הראשונה, גם אם הקריאה חזרה.

## elevator.py
`Elevator(config, door_dwell_s)`: מעלית מדומה.
| שיטה | תפקיד |
|---|---|
| `add_request(passenger)` | משבצת נוסע למעלית הזו |
| `step(dt)` | מקדמת `dt` שניות. מחזירה אירועים `(time, "PICKUP" / "DROPOFF" / "FULL", passenger, floor)` |
| `state()` | מחזירה `ElevatorState` (מילון), כולל `persons` ו-`load_kg` |
| `queue()` | העצירות המתוכננות, לפי LOOK. כולל גם את מי שנמצא באמצע כניסה, כדי שהתור לא יהיה ריק לרגע |
| `is_idle()`, `is_overloaded()` | בדיקות מצב. נסיעה לחנייה נחשבת "פנויה" |
| `go_park(floor)` | מעלית פנויה נוסעת לקומת המתנה בדלתות סגורות. בקשה חדשה גורמת לה לנסוע אליה, ואם הבקשה מאחוריה היא עוצרת בקומה הראשונה שאפשר ואז חוזרת |
| `start_sweep()` | מצב "מעלית שבת": המעלית מתעלמת מצרכי הנוסעים, עולה ויורדת ועוצרת בכל קומה |
| `position()` | מיקום מדויק בקומות (שבר בזמן תנועה), בשביל ה-GUI |

## allocation.py
לכל כללי ההקצאה (שתי השיטות כאן, וארבעת הכללים ב-`baselines.py`) אותן שתי פעולות, כך שאפשר להחליף ביניהם. כולם מקבלים את מילון ההגדרות של החוזה בבנאי.
| מחלקה | תפקיד |
|---|---|
| `Allocator` | מחלקת בסיס. מחזיקה `ElevatorModel` אחד לכל מעלית |
| `NearestElevator` | בסיס להשוואה: המעלית הקרובה ל-`src` (שלא צפויה להיות מלאה) |
| `LowestAddedTime` | השיטה שלנו: העלות הנמוכה ביותר (זמן הנוסע החדש + עיכוב לאחרים) |

| שיטה | תפקיד |
|---|---|
| `update_state(state)` | מקבלת `ElevatorState` ומתקנת את המודל |
| `allocate(request)` | מקבלת `Request`, מחזירה `Response`, ורושמת את ההקצאה |

ל-`ElevatorModel` יש `floor`, `direction`, `waiting` (רשימת `(request_id, src, dst)`), `onboard` (רשימת `(request_id, dst)`), `load_kg` (קריאת חיישן המשקל האחרונה, אם יש) ו-`max_weight_kg`.

איך מסיקים את המודל, כי ב-`ElevatorState` אין כיוון ואין רשימת נוסעים:
- הכיוון נקבע מהדיווח הנוכחי בלבד: מהעצירה הראשונה ב-`queue` (ואם המעלית כבר שם, מהעצירה שאחריה). תור ריק פירושו פנויה.
- נוסע ממתין ש-`src` שלו יצא מהתור נחשב כמי שנכנס.
- נוסע בפנים ש-`dst` שלו יצא מהתור נחשב כמי שיצא.
- אם `persons` מדווח ונמוך ממה שהמודל סופר, העודפים נדחו (המעלית מלאה).
- דיווח ישן יותר מהאחרון מתעלמים ממנו.

האומדן: מסלול ה-LOOK נסרק עצירה אחר עצירה, ובכל עצירה מחשבים נסיעה, פתיחת דלת, כניסה ויציאה לפי הממוצע, המתנה וסגירה. יחד עם זה עוקבים אחרי מספר הנוסעים והמשקל (בהנחה של 75 ק״ג לנוסע שנכנס). אם אחד מהם עובר את המרבי, המעלית נחשבת מלאה.
פישוטים: מעלית נחשבת כמתחילה מעמידה בקומה האחרונה שדווחה (הדיווח לא אומר כמה היא התקדמה בנסיעה). אם כל המעליות המתאימות צפויות להיות מלאות, העלות כוללת גם את הזמן עד שהמעלית תסיים את המסלול שלה.

## simulation.py
`Simulation(config, requests, algorithm, door_dwell_s, dt=0.1, parking=None, park_after_idle_s=5, sweep=False)`
- `parking` הוא `{elevator_id: {period_name: "lobby" / "upper" / None}}` (ברירת מחדל: `settings.IDLE_PARKING`; `{}` פירושו שכל מעלית נשארת במקומה). מעלית פנויה נוסעת לקומת ההמתנה אחרי `park_after_idle_s` שניות.
- `sweep=True` מפעיל על כל המעליות את מצב "מעלית שבת".

| שיטה | תפקיד |
|---|---|
| `run()` | מקדמת את הזמן בצעדים של `dt`, מדווחת לאלגוריתם על מצב כל מעלית, שולחת כל בקשה בזמנה, ומחזירה את השורות של `output.csv` |
| `summary()` | מספר נוסעים, קריאות חוזרות, המתנה ממוצעת, זמן כולל ממוצע וזמן כולל מרבי |
| `weights()` | משקל כל נוסע (ל-GUI) |

פונקציות נוספות: `parking_floor`, `period_at`, `save_gui_data` (כותבת את `gui/data.js`), `check_config`, `check_requests` (כללי סעיף 13 בחוזה), `load_requests`, `save_output`.

- משקלי הנוסעים ומהירות הכניסה מוגרלים מ-`seed + 1`, כך שכל אלגוריתם מקבל בדיוק אותם נוסעים.
- נוסע שלא הצליח להיכנס קורא שוב עם מזהה חדש (`R7.1`, `R7.2`...), אחרי שהדלתות נסגרו. למזהה הישן נשארת רק שורת `ASSIGN`. הזמנים נמדדים מהקריאה הראשונה.

## baselines.py, experiments.py וקבצים נלווים
- `baselines.py`: `RoundRobin`, `LeastLoaded`, `RandomChoice` ו-`ShabbatAllocator`, עם אותן `update_state` ו-`allocate` (רק למחשב, לא ל-ESP32).
- **מצב מעלית שבת:** `Elevator.start_sweep()`. נוסע נכנס רק כשהמעלית נוסעת בכיוון שלו. `ShabbatAllocator` בוחר את המעלית שתגיע ראשונה לקומת הנוסע ואחר כך תעבור ביעד.
- `experiments.py`: מריץ את כל הכללים בשלושה מבנים וכותב את `docs/experiments.md`.
- `more_elevators.py`: בודק 2, 3 ו-4 מעליות. `tune_cost.py`: ניסוי לכוונון נוסחת העלות. `compare_seeds.py`: כמה seeds, עם חנייה וגם בלעדיה.

## metrics.py
קוראת `output.csv` ומחשבת מדדים בלי להריץ את הסימולציה: `load_output(path)`, `check_rows(rows)` (מוצאת DROPOFF לפני PICKUP, ASSIGN חסר, שורה בקומה לא נכונה...), `compute_metrics(rows)`.
היא מציגה שתי תצוגות: לפי מזהה בקשה (ההגדרה בחוזה, `total = DROPOFF - ASSIGN`), ולפי נוסע, מהקריאה הראשונה. קריאה חוזרת (`R7`, `R7.1`) מחוברת לפי מוסכמת המזהים של הסימולטור שלנו. מזהים שלא עוקבים אחריה נחשבים נוסעים נפרדים.

## gui/index.html
דף סטטי, בלי שרת, בעברית. הוא קורא את `gui/data.js` (ההגדרות, שורות ה-`output.csv` של כל כלל, מיקומי המעליות לאורך הזמן, משקלי הנוסעים ומספרי הסיכום) ומצייר מחדש את הבניין בכל רגע.
- בתפריט שמעל כל בניין בוחרים את כלל ההקצאה, ומתחת לתפריט מופיע הסבר קצר על התנועה של הכלל.
- מוצגים בכל מעלית מספר הנוסעים והמשקל (ק״ג), והיא נצבעת באדום כשהיא מלאה באחד מהם.
- הכפתור "השוואת כל הכללים" מציג טבלת סיכום.
- `#l=shabbat&r=lowest` בכתובת בוחר כללים, `#t=300` פותח בשנייה 300, ו-`#compare` פותח את הטבלה.

## esp32/ ו-esp_link.py
ראו `esp32/README.md`. `Node.handle(message) -> dict` הוא המוח (הגדרות, בקשה, שגיאה). `serve(handler, host, port)` הוא שרת TCP של שורת JSON אחת להודעה (אותו קוד רץ על הלוח ועל המחשב). `RemoteAllocator(config, host, port)` הוא הצד של המחשב: יש לו `update_state` ו-`allocate` כמו לאלגוריתמים המקומיים, ולכן `Simulation` משתמשת בו בלי שום שינוי. הוא שומר דיווח שהשתנה (קומה, תור, מספר נוסעים או משקל) ושולח אותו עם הבקשה הבאה. `close()` סוגר את החיבור, ו-`requests_sent` סופר כמה בקשות נשלחו.

## מה שעוד לא נעשה
הרצה על חומרה פיזית.
