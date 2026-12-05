# The mileage where cars break: what owner complaints say about 20 common problems

By Elijah Westbrook · December 5, 2026

If you're buying a used car with 70,000 miles on it, you're not buying it at a random point in its life. You're buying it right as the expensive stuff starts. This article maps where that zone starts and ends, using the owner complaints behind our scores.

> **The short version:** Most big problems show up between about 60,000 and 100,000 miles. Stalling and power loss tend to come first, in the 60s. The expensive ones (engine failure, transmission failure, overheating) cluster in the high 80s and 90s. Rust and hybrid batteries come last, past 100,000. One odd exception is phantom braking, which shows up around 12,000 miles.

## Where the numbers come from

Every year page on Lemon Index lists the problems owners report most for that model-year. Many of those complaints include the mileage when the problem started, and some include what the owner paid to fix it.

I grouped those top problems across 198 models and 2,258 model-years. For each problem I took the middle mileage owners reported, and the middle bill where owners wrote one down.

A few honest limits. These are owners who filed complaints with NHTSA, not every owner. The bills are what owners say they paid, not shop quotes. And I'm only counting each model-year's top few problems, so the real totals are higher than what you'll see here.

## The early stuff: under 60,000 miles

**Sunroof leaks or shattering: about 45,000 miles.** This is the earliest common problem in the data. If the car has a big glass roof, check the headliner for water stains and look for fresh glass.

**Infotainment screen or radio: about 48,000 miles.** Annoying more than dangerous. Still, a dead screen can mean no backup camera, so test both on the drive.

**Rough or hard shifting: about 49,000 miles.** This is the early warning sign, not the failure itself. If a car with 50,000 miles already shifts hard, I'd expect it to get worse, not better.

**Ball joints and control arms: about 56,000 miles.** The typical owner bill was around $900. A clunk over bumps on the test drive is the thing to listen for.

## The middle: 60,000 to 80,000 miles

**Throttle body and loss of power: about 60,500 miles.** Owners describe the car suddenly losing power while driving. The typical bill was about $1,400, so it's fixable, but scary when it happens on a highway.

**Engine stalling: about 68,000 miles.** This is the single most common top problem in the whole set, with more than 71,000 owner complaints. If a seller says "it stalled once but it's fine now," take that seriously.

**Fuel pump: about 70,000 miles.** The typical bill was about $1,240. A long crank before it starts, especially when warm, is the classic sign.

**Steering rack or power steering: about 77,000 miles.** The typical bill was about $1,900. The worst model-year here was the 2010 Ford Fusion, with over 1,000 owner complaints about it.

## The expensive zone: 80,000 to 100,000 miles

This is where I'd be most careful. The problems here aren't the most common, but the bills are the biggest.

**Timing chain: about 83,000 miles.** The typical bill was about $3,500. The 2018 Ford F-150 had the most complaints, and its owners reported it earlier, around 69,000 miles.

**Coolant leaks and overheating: about 85,000 miles.** The typical bill owners wrote down was about $7,050, which is a lot for a coolant problem. Three Ford models, the Escape, Edge and Fusion, account for 436 of the 706 bills behind that figure, at a typical $8,000; bills on every other model typically ran about $4,000. If a seller says a car "runs a little hot," ask for the cooling-system repair records before you buy.

**Transmission failure: about 86,000 miles.** The typical bill was about $4,000. The 2003 Honda Accord led this one, with its owners reporting failure around 97,000 miles.

**Oil consumption: about 89,500 miles.** The typical bill was about $3,000. The 2017 Hyundai Santa Fe had the most complaints, with the 2007 Toyota Camry close behind.

**Engine failure: about 91,000 miles.** The typical bill was about $8,000, the biggest of any common problem. The 2017 Ford Escape had the most owner complaints here.

## Past 100,000 miles

**Hybrid battery or inverter: about 104,000 miles.** The typical bill was about $8,900. If you're buying a high-mileage hybrid, ask whether the battery has ever been replaced, because that's worth real money.

**Rust and frame corrosion: about 107,000 miles.** The typical bill was about $1,125, though frame rust can end a car's life outright. The 2003 Chevy Silverado had the most complaints, so get under any older truck with a flashlight.

## The weird one: phantom braking at 12,000 miles

Phantom braking is when the car's collision system slams the brakes for nothing. Owners report it around 12,000 miles, far earlier than anything else on this list.

That's because it isn't wear. It's software and sensors, so it shows up almost right away. The model-years with the most complaints were the 2021 Tesla Model Y, the 2022 Tesla Model 3 and the 2018 Honda Accord.

## Matching the checks to the odometer

If the car is under 60,000 miles, I'd focus the test drive on shifting, clunks and the screen. Those are the early signs.

If it's between 80,000 and 100,000, I'd want receipts. Ask for coolant, transmission fluid and oil-change records, because those are the cheap services that prevent the $4,000 to $8,000 bills.

Past 100,000, I'd get it on a lift. Rust and a tired hybrid battery are both things you can't see from the driver's seat.

## Your car's own timeline

These are averages across hundreds of cars. Your car's model-year might break earlier or later, so look it up:

- Every model-year's top problems and mileage: [/cars/](/cars/) (example: [/cars/ford-fusion/2010/](/cars/ford-fusion/2010/))
- Repair bills by part: [/repair-cost/transmission-replacement/](/repair-cost/transmission-replacement/), [/repair-cost/timing-chain/](/repair-cost/timing-chain/), [/repair-cost/hybrid-battery/](/repair-cost/hybrid-battery/)
- Symptoms: [/symptoms/car-stalls-while-driving/](/symptoms/car-stalls-while-driving/), [/symptoms/engine-overheating/](/symptoms/engine-overheating/)
- The years to skip: [/rankings/worst-years/](/rankings/worst-years/)

## Sources

- NHTSA vehicle owner complaints (ODI), 2000 to 2026 model years
- Lemon Index analysis of those complaints ([method](/method/))

---

## Data notes (for review, not for publishing)

All numbers come from `lemonindex-site/data/top_fails.json`: `{model: {year: {top: [{t, n, mi: [p25, median, p75, n_with_miles], cost: [p25, median, p75, n_bills]}]}}}`.

- "198 models, 2,258 model-years" = the counts of models and model-years in the file.
- Mileage per problem = the median of each model-year's `mi[1]`, weighted by `mi[3]`. Bill = the median of `cost[1]`, weighted by `cost[3]`.
- Bill sample sizes, which mark the weak ones: sunroof $4,000 (n=29, not used for that reason), infotainment $1,400 (n=23, not used), headlights $962 (n=39, not used).
- Per-problem figures:
  - Sunroof 45,000
  - Infotainment 48,000
  - Rough shifting 49,000
  - Ball joint 56,461 / $900 (n=144)
  - Throttle 60,500 / $1,400 (n=288)
  - Stalling 68,073 / 71,248 complaints / $2,000 (n=1,509)
  - Fuel pump 70,000 / $1,242 (n=364)
  - Steering 77,000 / $1,900 (n=1,274)
  - Timing chain 82,854 / $3,500 (n=281)
  - Coolant 85,000 / $7,050 (n=706)
  - Transmission failure 86,000 / $4,000 (n=1,302)
  - Oil consumption 89,500 / $3,000 (n=300)
  - Engine failure 91,000 / $8,000 (n=1,176)
  - Hybrid battery 104,000 / $8,900 (n=70)
  - Rust 107,000 / $1,125 (n=537)
  - Phantom braking 12,000 / p25 to p75 2,516 to 26,102
- Example model-years (`n`, `mi[1]`):
  - Fusion 2010 steering: 1,028 / 100,000
  - F-Series 2018 timing chain: 237 / 68,750 (F-Series = F-150 on the site)
  - Accord 2003 transmission failure: 385 / 97,000
  - Santa Fe 2017 oil: 231 / 86,000; Camry 2007 oil: 220 / 97,320
  - Escape 2017 engine failure: 469 / 79,000
  - Silverado 2003 rust: 660 / 83,679
  - Phantom braking: Model Y 2021 215, Model 3 2022 194, Accord 2018 159
- **Coolant bills by model (label-based, used in the text, 12-05 edit):** from `top_fails.json` "Coolant leak / overheating" `cost[3]` summed by model: 706 bills; Escape 230 + Edge 122 + Fusion 84 = 436 (62%), weighted median `cost[1]` $8,000 (17 model-years); all other models 270 bills, weighted median $4,000 (32 model-years). This replaces the earlier "about a third of all the bills" line, which came from the spot-check below.
- **Coolant spot-check (done 12-05, NOT used in the text):** the engine-replacement split and the "coolant getting into the engine" wording were cut from the body in the 12-05 edit because they rest on an ad-hoc text match, not a site label. Kept here for review only. I re-ran the `data_top_fails.py` matching (same coolant/overheat regex, same join of owner bills from `repair_costs.json` by NHTSA id) against the full complaint texts in `3 Lemon Index/data/complaints.db`.
  - That gave 1,426 coolant/overheating complaints with a bill (all model-years with a bill; the $7,050 / n=706 headline is the narrower set of model-years where coolant made the top-5 list, so the two n's differ on purpose).
  - Complaints whose text mentions an engine being replaced, rebuilt, seized or blown (regex on the complaint text): 535 of 1,426, median bill $7,500. The other 891: median $2,000. Of the 635 bills of $5,000 or more, 394 mention it (62%); of the 603 bills under $3,000, 89 (15%). The text match is rough, so read these as approximate.
  - Ford Escape, Edge and Fusion: 464 of the 1,426 bills, median $8,000 (all other models, 962 bills, median $2,500). In the 354 bills of $5,000+ for those three, 230 describe coolant getting into the cylinders or engine ("coolant intrusion" in the owner's words) and 279 mention an engine replacement. Sample complaints read: 2017 Edge, 2017 and 2018 Escape, 2019 Mustang.
  - I state no cause beyond what owners wrote; the sentence says "owners often describe".
  - The data says nothing about whether those bills were covered or reimbursed later.
