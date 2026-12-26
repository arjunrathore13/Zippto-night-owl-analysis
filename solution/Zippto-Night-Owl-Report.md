# Zippto Night Owl — Analyst Report

Seedhi baat pehle: **night delivery abhi paisa kha rahi hai** — har night order
par **−₹21.52** ka contribution loss hai, jabki day order **+₹97.17** deta hai.
Lekin problem demand ki nahi hai, store cost ki hai: Bengaluru break-even ke
bahut paas hai (−₹1.77/order), Hyderabad aur Gurugram sabse zyada drag kar
rahe hain. Free-delivery experiment kaam kiya — **+14.85% lift** — lekin
delivery fee chhodne ki keemat us lift se zyada hai, isliye use aise hi
roll out karna margin aur bigaadega.

## Definitions (questions.md se, exactly)

- **Night** = 00:00–04:00 IST placed. **Since launch** = 28 Sep 2026 00:00 IST
  ke baad placed. Saare answers cleaned data par hain.
- Net revenue = 22% × (GMV − discount) + delivery fee. Packaging ₹7/order.
  Rider cost IST hour ke hisaab se (raat 0–3 baje ₹58/order).
- Night store cost = ₹2,300 × 16 night-enabled stores × **56 nights**
  (28 Sep–22 Nov 2026, data ka last delivered din) = **₹20,60,800**,
  khaali store-nights samet. Ye 29,343 night orders par baanta gaya
  = ₹70.23/order. Day orders par ye cost nahi hai.

## Cleaning — kya mila, kya hataya

| Step | Rows |
|---|---:|
| Raw rows (orders.csv) | 340,249 |
| Duplicate order_id rows hataye | −3,702 |
| Test orders hataye (is_test, dedupe ke baad) | −900 |
| Bache | 335,647 |
| — DELIVERED | 316,981 |
| — REFUNDED (negative rows, Q2/Q9 ke liye rakhe) | 10,005 |
| — CANCELLED (order questions se bahar) | 8,661 |

Traps jo pakde gaye:

1. **UTC vs IST timestamps:** `legacy_pos` rows UTC mein hain (`Z` suffix),
   `app` rows IST mein. Night/launch classification se **pehle** UTC ko +5:30
   karke IST banaya. Bina iske raat ke orders galat bucket mein jaate.
2. **Duplicates:** same `order_id` do baar — ek UTC copy, ek IST copy, baaki
   sab fields identical (kabhi city spelling alag). Sirf 1,133 exact full-row
   duplicates hain; sahi dedupe order_id par hai → **3,702 rows** hate.
3. **City spellings:** 13 variants → 4 sheher. Bombay/mumbai→Mumbai;
   Bangalore/BLR/`bengaluru␣` (trailing space!)→Bengaluru;
   Gurgaon/gurugram→Gurugram; Hyd/`hyderabad␣`→Hyderabad.
4. **Refunds:** alag negative rows hain, `order_id` = original + `-R`,
   original ke 6 ghante baad stamped. Inhe original order ke city/date/
   night-day se joda gaya (refund ke apne timestamp se nahi — wo raat ke
   order ko din mein dhakel deta). Saare 10,005 refunds ek delivered order
   se link hote hain.
5. **Pre-launch raat khaali hai:** launch se pehle ek bhi 00:00–04:00 order
   nahi hai — night service sach mein 28 Sep se shuru hui, data consistent hai.

## 12 answers

| # | Sawaal | Answer |
|---|---|---|
| Q1 | Cleaned delivered orders (16 weeks) | **316,981** |
| Q2 | Net GMV since launch, rank | 1. Bengaluru **₹3,21,23,772** · 2. Mumbai **₹2,91,64,027** · 3. Gurugram **₹1,70,17,373** · 4. Hyderabad **₹1,68,15,853** (total ₹9,51,21,024) |
| Q3 | Night share since launch | **16.89%** (29,343 / 1,73,726) |
| Q4 | AOV night vs day | **₹475.08** vs **₹575.30** |
| Q5 | On-time % night vs day | **80.31%** vs **66.58%** |
| Q6 | Contribution/order night vs day | **−₹21.52** vs **+₹97.17** |
| Q7 | Sabse negative night margin wala sheher | **Hyderabad, −₹52.14/order** (Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77) |
| Q8 | Night repeat rate | **85.72%** (7,687 / 8,968 customers ne 2+ night orders kiye) |
| Q9 | Refund rate night vs day | **2.72%** vs **1.81%** of GMV |
| Q10 | Duplicate rows hataye | **3,702** |
| Q11 | Raw UTC-timestamp rows | **1,02,224** (cleaning se pehle; duplicate/test/refund/cancelled samet) |
| Q12 | Night orders/assigned user | free_delivery **0.7467** (15,754/21,098) vs control **0.6501** (13,589/20,902) → **lift +14.85%** |

Har answer ke peeche ki query Excel ki `Answers` sheet mein hai;
`queries.sql` mein SQL version bhi hai (DuckDB dialect — is machine par
DuckDB nahi tha, isliye SQL run karke verify nahi hua; pandas script
`solve_zippto.py` run hokar Excel se match karta hai).

## Business takeaways

1. **Night profitable nahi hai — store cost ki wajah se.** Store cost hata
   do toh night order +₹48.71 deta hai. Break-even ke liye ~47 orders/
   store-night chahiye; actual hai 32.7. Ya toh night stores kam karo
   (khaas karke Hyderabad/Gurugram jahan sirf ~23 orders/store-night hain),
   ya demand badhao.
2. **Bengaluru model hai, Hyderabad/Gurugram drag hain.** Bengaluru
   45 orders/store-night par lagbhag break-even hai. Hyderabad/Gurugram mein
   wahi 4-4 stores aadhi demand par khule hain — wahan 2 stores band karne
   se hi margin aadha sudhar jayega.
3. **Free delivery ne demand badhayi (+14.85%) lekin muft mein nahi.**
   Free group ne delivery fee ₹0 di, control ne ₹25/night order. Lift asli
   hai, par har free order par ₹25 chhoda gaya — night margin pehle se
   negative hai, isliye free delivery ko minimum-order-value ya
   sirf Bengaluru/Mumbai tak seemit rakhna samajhdari hogi.
4. **Raat ka customer loyal hai, basket chhota hai.** Repeat rate 85.72%
   bahut strong hai, lekin AOV din se ₹100 kam hai (₹475 vs ₹575) aur
   refund rate zyada hai (2.72% vs 1.81%). Raat mein basket badhane
   (combo/minimum value) aur quality par dhyaan margin ko seedha sudharega.
5. **Operations raat mein behtar hain.** On-time 80.31% vs din ke 66.58% —
   raat ko sadak khaali, rider tez. Problem service ki nahi, economics ki hai.

## Assumptions / judgment calls (judge ke saamne defend karne ke liye)

- **Duplicate ki definition:** same `order_id` = duplicate (3,702). Agar
  sirf exact full-row duplicates ginein toh 1,133 aayega — lekin UTC+IST
  copies ek hi order hain, isliye order_id wala number sahi hai.
- **Refund attribution:** original order ke city/date/night-day par, refund
  row ke apne timestamp par nahi.
- **Nights ki ginti:** 56 (28 Sep–22 Nov 2026 dono sire samet; 22 Nov data ka
  last delivered din hai, 23 Nov ki raat data mein hai hi nahi).
- **Margin mein refunds nahi ghataaye** — questions.md ki definition
  (net revenue − rider − packaging − night store cost) follow ki hai.
  Refunds ghata dein toh night margin aur ~₹13/order bigad jayega
  (₹3,78,998 / 29,343 orders) — ye baat khud bol dena, chhupana mat.
- **Q11 raw count hai** — cleaning se pehle ke saare rows, isliye isme
  duplicate/test/refund/cancelled UTC rows bhi shaamil hain.
- **Q12 denominator** saare assigned users hain, sirf order karne wale nahi.
- Costs cost_sheet ke hisaab se hain; rider cost placement hour par hai,
  delivery hour par nahi.
