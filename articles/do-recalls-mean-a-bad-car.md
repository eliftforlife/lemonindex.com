# Do recalls mean a bad car? Recall count vs Complaint Score for 2,813 model-years

By Elijah Westbrook · December 5, 2026

When a used car has a long recall list, people assume it's a lemon. To test that, I put every scored model-year's recall count next to its Complaint Score.

> **The verdict:** Not by itself. More recalls does tend to go with a worse Complaint Score, but loosely. Model-years with 10 or more recalls have a typical score of 97 (about average), and a quarter of them score 60 or better. Going the other way, two of the worst scores in our data, the 2017 Chevy Volt and 2007 Ford Freestyle, have zero recalls. A recall count tells you how many fixes were issued. It doesn't tell you how many owners had trouble.

## The data behind the table

Each model-year page lists the NHTSA safety recalls for that model-year, and the Complaint Score. The score is built from complaints owners filed in the car's first three years, divided by how many were sold. 100 is the average car, and lower is better.

I used 2,813 model-years that have a score. I left out 620 that can't be scored fairly (for example, trucks whose maker reports sales as one number) and 336 recent ones flagged as too new. A "recall" here means one recall campaign for that model-year, whether it covered a few thousand cars or a million. So a count of 10 isn't 10 problems of the same size.

## What the numbers say

Sort the model-years by their recall count and look at the typical score in each group:

| Recalls | Model-years | Typical score |
|---|---|---|
| 0 | 175 | 44 |
| 1 | 299 | 48 |
| 2 | 306 | 58 |
| 3 to 4 | 713 | 66 |
| 5 to 9 | 929 | 82 |
| 10 or more | 391 | 97 |

The trend is real. More recalls goes with a higher score at every step. A model-year with 10 or more recalls has about twice the typical score of one with none.

The share of really bad years goes up the same way. Of model-years with no recalls, 6% score 150 or worse. With 5 to 9 recalls it's 22%, and with 10 or more it's 30%.

But it's loose. A common statistic for how well one number predicts another (rank correlation) comes out at 0.31 out of 1. Put simply, the recall count explains only about a tenth of why one model-year scores better than another. Looking only at model-years with at least 100 complaints (838 of them), it drops to 0.18.

## Recalls aren't the same as problems

The cleanest examples go in both directions.

**Lots of recalls, few complaints.** The 2002 Honda Civic has 24 recalls and a score of 59, built on 190 complaints. The 2003 Civic is the same story (24 recalls, score 55, 136 complaints), and so is the 2005 Accord (24 recalls, score 50, 128 complaints). The 2006 Ford E-Series van has the most recalls of any scored year, 43, and a score of 38, but that score rests on only 43 complaints, so it's a thin example. [/cars/honda-civic/2002/](/cars/honda-civic/2002/)

Of the 391 model-years with 10 or more recalls, 103 (26%) score 60 or better. That's a lot of long recall lists attached to cars owners barely complained about.

**No recalls, lots of complaints.** The 2017 Chevy Volt has no recalls and a score of 856, more than eight times the average car. The 2007 Ford Freestyle has no recalls and scores 790. The 2020 Subaru Forester (297) and 2016 Nissan Titan (291) are in the same place. [/cars/chevrolet-volt/2017/](/cars/chevrolet-volt/2017/), [/cars/ford-freestyle/2007/](/cars/ford-freestyle/2007/)

Of the 175 model-years with no recalls, 120 (69%) score 60 or better, so zero recalls is usually a good sign. But 11 of them score 150 or worse. If a seller says "no recalls, so it's fine," those are the cars that prove it isn't a guarantee.

## The reverse is more reliable

Of the 271 model-years that score 200 or worse, 91.5% have 3 or more recalls, and the typical one has 6. Across all 2,813 model-years, 72% have 3 or more.

So a bad score nearly always comes with a few recalls, even though a long recall list doesn't predict a bad score. Treat it as a smoke detector with false alarms: if the car is bad it has probably already been recalled, but plenty of recalled cars are fine.

## It holds within a model too

Maybe the pattern is just brands, with some makers having both more recalls and more complaints. I checked by comparing years of the same model. For the 143 models with at least 8 scored years, the typical correlation within a model is 0.43, stronger than the all-cars figure of 0.31. In 122 of the 143, the more-recalled years tend to score worse.

So inside a model, the year with more recalls is a bit more likely to be the weaker year. That's a useful comparison for choosing between two years of the same car.

A caution on the same point: the 2003 Accord has 24 recalls and a score of 150, which is bad. The 2005 Accord also has 24 recalls and scores 50, which is good. So even inside one model, the count alone doesn't settle it. [/cars/honda-accord/2003/](/cars/honda-accord/2003/)

## Is it just older cars?

No. I split the model-years into five-year blocks. The typical recall count is similar in every block: 5 for 2000 to 2005, 5 for 2006 to 2010, 4 for 2011 to 2015, 4 for 2016 to 2020, and 3.5 for 2021 and later.

The link between recalls and score appears in every block, and it's strongest in the newest (0.63 for 2021 and later, 244 model-years). In that block, model-years with 5 or more recalls have a typical score of 114, against 36 for those with 0 or 1.

## Using a recall list when you shop

Don't rule a car out because its recall list is long. Rule it out, or in, with the Complaint Score and the problems on its page, and use the recall list for what it's for: finding the free fixes. Recall repairs cost nothing at a dealer, but only if they're still open on that exact car, so check the VIN at [/vin/](/vin/). The recall pages are at [/recalls/](/recalls/).

Between two years of the same model, the one with more recalls is somewhat more likely to be the weaker year, but check the scores side by side. Years to skip across every brand are at [/rankings/worst-years/](/rankings/worst-years/), and how the score works is at [/method/](/method/).

## Sources

- NHTSA recall campaigns and vehicle owner complaints (ODI), 2000 to 2026 model years
- Annual U.S. sales figures used to scale complaints ([method](/method/))
- Lemon Index Complaint Score

---

## Data notes (for review, not for publishing)

Source: `lemonindex-site/docs/assets/vr/<model>.json` → `years[Y]` fields `li` (Complaint Score), `rc` (number of NHTSA recall campaigns for that model-year), `early`, `n`. 266 model files, 3,769 model-years in all.

- Included: `li` not null and `early` false = 2,813. Excluded: 620 with `li` null (e.g. F-Series "complaints only, no sales figure to score"), 336 `early: true`. No model-year has `rc` null.
- `rc` is a count of recall campaigns, not units or severity. `data/recall_units.json` has units per campaign but I did not use it.
- Buckets (n, median `li`): rc 0: 175, 44; 1: 299, 48; 2: 306, 58; 3 to 4: 713, 66; 5 to 9: 929, 82; 10+: 391, 97. Share with `li` >= 150: 6.3%, 6.7%, 9.8%, 12.9%, 22.4%, 30.2%. Share with `li` <= 60: 68.6%, 63.2%, 52.3%, 44.5%, 32.2%, 26.3%. The text rounds 6.3 to 6%, 22.4 to 22%, 30.2 to 30%.
- Spearman rank correlation (self-computed, ties averaged): all 2,813 = 0.315; model-years with `n` >= 100 (838) = 0.180. "About a tenth" = 0.315^2 = 0.099 of rank variance, a rough statement only.
- By 5-year block (n, Spearman, median `rc`): 2000 to 2005 584, 0.17, 5; 2006 to 2010 621, 0.15, 5; 2011 to 2015 667, 0.36, 4; 2016 to 2020 697, 0.34, 4; 2021 to 2026 244, 0.63, 3.5. 2021+: median `li` with rc 5+ = 114.5 (100 model-years), with rc 0 to 1 = 36 (61). The text says "strongest in the newest" and doesn't give the older blocks' correlations (0.15 to 0.17 are weak).
- Within-model: models with 8+ scored years = 143; median within-model Spearman 0.43; 122 positive, 21 negative.
- Extremes: rc 10+ = 391 model-years, `li` <= 60: 103 (26%), `li` >= 150: 118 (30%), median 97. rc 0 = 175: `li` <= 60: 120 (69%), `li` >= 150: 11 (6%). `li` >= 200 = 271 model-years, 91.5% with rc >= 3, median rc 6; baseline rc >= 3 across all = 72.3%.
- Examples (li, rc, `n`): Civic 2002 59, 24, 190 (now the lead example, 12-05); Civic 2003 55, 24, 136; Accord 2005 50, 24, 128; E-Series 2006 38, 43, 43 (highest rc scored; now marked thin in the text, `n` = 43 first-3-year complaints); Civic 2002 59, 24; Civic 2003 55, 24; Accord 2005 50, 24; Accord 2003 150, 24; Volt 2017 856, 0; Freestyle 2007 790, 0; Forester 2020 297, 0; Titan 2016 291, 0.
- **Unsure / caveats:** (1) The score uses first-3-year complaints, while a recall can arrive in any year, so the two are measured over different windows. (2) 33% of model-years have fewer than 30 complaints (`n` < 30), so their scores are noisy; I used the n >= 100 correlation to show it. (3) I did not control for sales volume or body type. (4) "The one with more recalls is somewhat more likely to be the weaker year" (reworded 12-05 from a garbled line) is from the within-model median 0.43, not a per-pair rate. (5) Scores are first-3-years, so recent (2023+) years are excluded.
