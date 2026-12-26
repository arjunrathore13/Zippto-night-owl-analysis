# Zippto Night Owl — Power BI Live Dashboard Guide

Arjun, ye pack isliye banaya hai taaki tum dashboard **khud Power BI mein
banao** aur har number defend kar sako. Data pehle se cleaned hai
(wahi cleaning jo 12 answers mein use hui thi), tumhe sirf import,
relationships, measures aur visuals lagane hain. Kul time: **45–60 minute**
pehli baar mein.

**Folder mein kya hai:**

| File | Kya hai | Rows |
|---|---|---:|
| `fact_orders_clean.csv` | Cleaned delivered orders, saare 16 hafte | 316,981 |
| `fact_orders_clean.zip` | Upar wali file ka zip (share karne ke liye) | — |
| `dim_store.csv` | Store master (city, night_enabled) | 28 |
| `dim_city.csv` | City master (stores ki ginti) | 4 |
| `dim_date.csv` | Date table | 112 |
| `night_store_cost.csv` | Har night store × har raat ka ₹2,300 cost | 896 |
| `experiment_customer.csv` | Har customer: group + night orders | 42,000 |
| `experiment_summary.csv` | Experiment ka summary (check ke liye) | 2 |
| `margin_waterfall.csv` | Waterfall chart ke components | 8 |
| `city_night_economics.csv` | Orders/store-night vs break-even | 4 |
| `cleaning_funnel.csv` | Cleaning funnel ke stages | 4 |
| `DAX-Measures.txt` | Copy-paste DAX measures | — |
| `build_powerbi_pack.py` | Ye CSVs banane wali script (reproducibility) | — |

Definitions yaad rakho: **Night = 00:00–04:00 IST**, **Since launch =
28 Sep 2026 ke baad**. Ye dono columns fact table mein pehle se bane
hain (`period`, `since_launch`), tumhe Power Query mein kuch nahi karna.

---

## Step 1 — Power BI Desktop mein import

1. Power BI Desktop kholo → **Get data → Text/CSV**.
2. Ek-ek karke ye files import karo: `fact_orders_clean.csv`,
   `dim_store.csv`, `dim_city.csv`, `dim_date.csv`,
   `night_store_cost.csv`, `experiment_customer.csv`,
   `margin_waterfall.csv`, `city_night_economics.csv`,
   `cleaning_funnel.csv`.
   (`experiment_summary.csv` optional hai, sirf cross-check ke liye.)
3. Har file par **Load** dabao (Transform ki zaroorat nahi — data
   pehle se saaf hai). Fact file 42 MB hai, load mein 10–20 second
   lagenge, ghabrana mat.
4. Table ke naam file ke naam jaise hi rehne do — DAX measures
   inhi naamon par likhe hain.

### Data types check karo (Table view mein)

Power BI zyadatar types khud pehchan lega, bas ye confirm kar lo:

| Table.Column | Type |
|---|---|
| fact_orders_clean.order_date_ist | Date |
| fact_orders_clean.order_datetime_ist | Date/Time |
| fact_orders_clean.is_night / since_launch / on_time | True/False |
| fact_orders_clean.gmv, discount, delivery_fee, net_revenue, rider_cost, packaging_cost, refund_amount, net_gmv | Decimal Number |
| fact_orders_clean.hour_ist, promised_minutes | Whole Number |
| dim_date.date, week_start | Date |
| dim_date.is_since_launch | True/False |
| dim_store.night_enabled | True/False |
| night_store_cost.night_date | Date |
| night_store_cost.store_cost | Decimal Number |

Agar `is_night` type Text dikhe, toh column select karke
**Column tools → Data type → True/False** kar do. `TRUE/FALSE`
values CSV mein isi liye aise likhi hain.

---

## Step 2 — Relationships (Model view)

Left side se **Model view** kholo. Power BI kuch relationships khud
bana dega; jo galat hon unhe delete karke ye wali banao. Drag karke
column ko column par chhodo:

| From (many side) | To (one side) | Cardinality |
|---|---|---|
| fact_orders_clean[store_id] | dim_store[store_id] | Many-to-one |
| fact_orders_clean[order_date_ist] | dim_date[date] | Many-to-one |
| night_store_cost[store_id] | dim_store[store_id] | Many-to-one |
| night_store_cost[night_date] | dim_date[date] | Many-to-one |
| dim_store[city] | dim_city[city] | Many-to-one |
| experiment_customer[city] | dim_city[city] | Many-to-one |

**Jo relationships NAHI banani:**
- `fact_orders_clean[city]` ko kahin mat jodo. City filter
  `dim_city → dim_store → fact` ke raaste aayega. Isi se city
  select karne par night store cost bhi usi city ka rehta hai.
  Agar fact[city] se slicer loge toh margin galat hoga — ye is
  dashboard ka sabse bada trap hai.
- `margin_waterfall`, `city_night_economics`, `cleaning_funnel`
  ko kisi se mat jodo — ye standalone chart tables hain.

Cross-filter direction sab jagah **Single** rakho (default).

### dim_date ko date table mark karo

Table view mein `dim_date` select karo → **Table tools → Mark as
date table** → date column = `date`. Isse time-intelligence
functions sahi chalenge aur auto date hierarchy band ho jayegi
(jo humein chahiye bhi nahi, humari apni week/month columns hain).

---

## Step 3 — DAX measures banao

`DAX-Measures.txt` kholo. Har measure ke liye:
**Modeling → New measure** → paste → Enter.

Pehle **Section 1 (base)** aur **Section 2 (SL)** ke measures banao,
phir experiment wale. File ke upar slicer logic samjhaya hai —
**ek baar padh zaroor lena**, khaaskar ye:

- **SL measures** (KPI cards ke liye): since_launch andar force hai,
  city slicer chalta hai.
- **Base measures** (charts/exploration): saare slicers chalte hain.

Number formats file ke Section 5 mein diye hain — measure select
karke **Measure tools** tab se format set karo (% wale measures par
0.00% lagana mat bhoolna, warna 16.89 ki jagah 0.17 dikhega).

---

## Step 4 — Theme (night look)

**View → Themes → Customize current theme** mein ye rang rakho —
raat wala dashboard, raat jaisa dikhe:

| Role | Color |
|---|---|
| Background (page) | `#0B1226` deep navy |
| Visual background | `#141E3C` |
| Primary / Night | `#2DD4BF` teal |
| Accent / Day | `#FB923C` orange |
| Negative / loss | `#F87171` red |
| Text | `#E5E7EB` |

Page background: **Format page → Canvas background → #0B1226**,
transparency 0%. Cards ka background #141E3C rakho toh navy par
saaf dikhenge. Night hamesha teal, Day hamesha orange — har chart
mein yahi rakho, judge ko bina legend padhe samajh aayega.

---

## Step 5 — Page 1: Overview

Upar title textbox: **"Zippto Night Owl — Night Delivery Dashboard"**
aur chhoti line: *"Night = 00:00–04:00 IST · Since launch = 28 Sep 2026"*

**Slicers** (page ke upar ya left mein):
- City: `dim_city[city]` — dropdown ya tile style
- Period: `fact_orders_clean[period]`
- Since Launch: `fact_orders_clean[since_launch]` — isse **TRUE**
  select karke rakho (base-measure charts ke liye). SL cards isse
  ignore karte hain, toh koi nuksaan nahi.

Slicers ko baaki pages par bhi chahiye toh slicer select karke
**View → Sync slicers** se pages tick kar do.

**KPI cards** (Card visual, ek-ek measure):
1. Total Orders SL → **173,726**
2. Night Share % SL → **16.89%**
3. Net GMV SL → **₹95,121,024**
4. Contribution per Night Order SL → **−₹21.52** (red font)
5. Contribution per Day Order SL → **+₹97.17** (teal/green font)
6. Experiment Lift % → **+14.85%**

**Charts:**
- **City Net GMV**: Clustered bar chart — Axis `dim_city[city]`,
  Values `[Net GMV SL]`. Descending sort rakho (Bengaluru upar).
  Data labels on.
- **Night vs Day orders**: Donut chart — Legend
  `fact_orders_clean[period]`, Values `[Total Orders SL]`.
  Night teal, Day orange.
- **Weekly trend** (optional lekin accha lagega): Line chart —
  Axis `dim_date[week_start]`, Values `[Total Orders]`,
  Legend `fact_orders_clean[period]`. Launch ke baad raat wali
  line 0 se uthti dikhegi — kahani khud bolti hai.

## Step 6 — Page 2: Night vs Day

- **AOV / On-Time / Refund**: teen chhote clustered column charts.
  Har ek mein Axis `fact_orders_clean[period]`, Values kram se
  `[AOV]`, `[On-Time %]`, `[Refund Rate %]` (base measures —
  Since Launch slicer TRUE rakha hai, toh numbers Q4/Q5/Q9 wale
  hi aayenge: AOV 475 vs 575, on-time 80.3% vs 66.6%,
  refund 2.72% vs 1.81%).
- **Margin waterfall**: Waterfall chart visual lo —
  Category `margin_waterfall[category]`,
  Y-axis `margin_waterfall[amount_per_order]`,
  aur visual-level filter mein `margin_waterfall[period] = Night`
  lagao. Category ko `sort_order` se sort karo (column select
  karke **Sort by column → sort_order**, warna alphabetical ho
  jayega aur waterfall ulta-pulta dikhega).
  Dikhega: Net Revenue +113.71 → Rider −58 → Packaging −7 →
  Night Store −70.23 → Total **−21.52**. Power BI total bar
  khud bana deta hai.
  Day wala dekhna ho toh filter Day kar do (store cost 0 hai,
  total +97.17).
  *Note:* ye table static hai (per-order components pehle se
  calculate kiye hue), isliye city slicer isse nahi badlega.
  City-wise margin Page 3 par live measure se hai.
- Neeche ek textbox mein takeaway: *"Ghata demand ka nahi,
  store cost ka hai — store cost hatao toh night order +₹48.71
  deta hai."*

## Step 7 — Page 3: City Profitability

- **Night margin by city**: Clustered bar — Axis `dim_city[city]`,
  Values `[Contribution per Night Order SL]`. Ascending sort
  (Hyderabad sabse upar/neeche, −52.14). Conditional formatting:
  bar color ke liye **Format → Bars → Color → fx (conditional)** —
  value < −20 red, −20 se 0 orange, > 0 teal. Bengaluru (−1.77)
  lagbhag zero par dikhega, yahi kahani hai.
- **Orders per store-night vs break-even**: Clustered column —
  Axis `city_night_economics[city]`,
  Values `city_night_economics[orders_per_store_night]`, aur
  **Analytics pane → Constant line = 47** (break-even) add karo,
  line ko red dashed rakho. Bengaluru 45 line ke paas,
  Hyderabad 22.6 / Gurugram 23.4 aadhe par.
  (Ye table bhi static hai; live version chahiye toh
  `[Orders per Store-Night]` measure use karo dim_city[city]
  axis ke saath, constant line ki jagah
  `[Break-Even Orders per Store-Night]` measure ko line chart
  combo mein daal do.)
- Table visual: `city_night_economics` ki saari columns —
  judge numbers padh sakta hai.

## Step 8 — Page 4: Experiment + Cleaning

- **Experiment lift**: Clustered column — Axis
  `experiment_customer[experiment_group]`,
  Values `[Orders per Assigned User]`. Data labels 4 decimal
  tak (0.7467 vs 0.6501). Upar card: `[Experiment Lift %]`
  → **+14.85%**, aur `[Assigned Users]` → 42,000.
  City slicer is page par clear rakho (warna sirf us city ke
  customers ka experiment dikhega — waise ye explore karne ke
  liye mazedaar hai, lekin headline number poore experiment ka hai).
- **Cleaning funnel**: Funnel chart — Category
  `cleaning_funnel[stage]`, Values `cleaning_funnel[rows]`,
  sort `sort_order` se. 340,249 → 336,547 → 335,647 → 316,981.
  Saath mein textbox: *"Duplicates = same order_id (UTC + IST
  copies) 3,702 · Test orders 900 · Raw UTC rows 102,224"*
  (Q10/Q11 ke jawab yahin dikh jayenge).

---

## Step 9 — Verification checklist (publish se pehle)

Koi slicer select nahi (Since Launch = TRUE chalega), phir check karo:

- [ ] Total Orders (base, bina filter) = **316,981**
- [ ] Total Orders SL = **173,726**, Night Orders SL = **29,343**
- [ ] Night Share % SL = **16.89%**
- [ ] Net GMV SL total = **₹95,121,024.41**; city bars:
      Bengaluru 32,123,771.74 · Mumbai 29,164,027.49 ·
      Gurugram 17,017,372.66 · Hyderabad 16,815,852.52
- [ ] AOV Night/Day SL = **₹475.08 / ₹575.30**
- [ ] On-Time % Night/Day SL = **80.31% / 66.58%**
- [ ] Contribution per Night/Day Order SL = **−₹21.52 / +₹97.17**
- [ ] City = Hyderabad select karo → Contribution per Night
      Order SL = **−₹52.14** (agar ye nahi aaya toh city slicer
      galat table se liya hai — `dim_city[city]` se lo)
- [ ] Night Repeat Rate % = **85.72%**
- [ ] Refund Rate % Night/Day SL = **2.72% / 1.81%**
- [ ] Orders per Assigned User = **0.7467 / 0.6501**, Lift **+14.85%**
- [ ] Waterfall total (Night) = **−21.52**, (Day) = **+97.17**

Sab tick ho jaye toh dashboard ke numbers 12 answers se match
karte hain. Ek bhi mismatch ho toh pehle relationships aur
slicer source check karo — wahi do jagah galti hoti hai.

---

## Step 10 — Publish: live link banana

1. Power BI Desktop mein **Home → Publish** → apna workspace
   chuno (My workspace chalega). Power BI account chahiye hoga —
   free account se publish ho jata hai, lekin **share karne ke
   liye dono taraf Pro license** lagta hai (free account se link
   sirf tum khud khol sakte ho). Competition/judge ko link dena
   hai toh pehle check kar lo ki tumhare paas Pro hai ya
   organization ka workspace mila hai.
2. Publish ke baad **app.powerbi.com** par report kholo.
3. Share: **Share button** → logon ke email daalo, ya
   **File → Embed report → Publish to web (public)** se public
   link banta hai. ⚠️ Publish to web matlab **koi bhi link wala
   data dekh sakta hai** — ye case-study data hai, phir bhi
   competition ke rules check karke hi public karo.
4. **Scheduled refresh:** CSV tumhare laptop par hai, toh cloud
   se auto-refresh nahi hoga. Options:
   - Data badle toh Desktop mein **Refresh** karke dobara Publish
     (is case ke liye kaafi hai — data fixed hai).
   - CSVs ko **OneDrive/SharePoint** par rakhkar wahan se import
     karo toh Power BI Service khud refresh kar lega.
   - On-premises data gateway lagao toh local files se bhi
     scheduled refresh hota hai, lekin is case ke liye overkill hai.
5. **Mobile:** Power BI mobile app (iOS/Android) mein wahi report
   khul jati hai. Phone par accha dikhe isliye Desktop mein
   **View → Mobile layout** se Page 1 ke cards ko upar-neeche
   arrange kar do — 2 minute ka kaam hai.

---

## Judge ke probable sawaal (dashboard se jawab)

- **"Night margin negative kyun hai?"** → Page 2 waterfall dikhao:
  store cost ₹70.23/order sabse bada kharcha hai, khaali
  store-nights samet. Break-even 47 orders/store-night, actual 32.7.
- **"Kaunsi city band karoge?"** → Page 3: Hyderabad/Gurugram
  ~23 orders/store-night par hain; wahan stores 4 se 2 karne se
  margin aadha sudhrega. Bengaluru model hai.
- **"Free delivery roll out karein?"** → Page 4: lift +14.85%
  asli hai, lekin ₹25/order fee chhodna padta hai aur margin
  pehle se negative hai — minimum order value ke saath, ya sirf
  Bengaluru/Mumbai mein.
- **"Data cleaning mein kya kiya?"** → Page 4 funnel + traps:
  UTC→IST conversion, order_id duplicates, city spellings,
  refund ko original order se jodna.
