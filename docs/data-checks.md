# Data checks

Written by `pipeline/validate.py`. Source: 2024 ACS 1-year PUMS against published 2024 ACS 1-year figures.

## Census control totals for the microdata

These must match exactly.

| Figure | Published | Ours | Match |
|---|---:|---:|---|
| Total population | 340,110,990 | 340,110,990 | yes |
| Total females (SEX=2) | 171,859,335 | 171,859,335 | yes |
| Age 25-34 | 46,117,271 | 46,117,271 | yes |
| Age 35-44 | 46,107,741 | 46,107,741 | yes |
| Age 0-4 | 18,305,390 | 18,305,390 | yes |

## Trait shares against published tables

Shares are of the whole population. The last column is the gap in standard errors, treating the two estimates as independent. They are not, because the microdata is part of the full sample, so this is a rough guide.

| Trait | Table | Published | Ours | Relative gap | Gap in SEs |
|---|---|---:|---:|---:|---:|
| Usually works from home | B08301 | 6.476% | 6.482% | +0.10% | +0.3 |
| Drives to work alone | B08301 | 33.657% | 33.673% | +0.05% | +0.4 |
| Carpools to work | B08301 | 4.461% | 4.464% | +0.05% | +0.1 |
| Commutes an hour or more | B08303 | 3.909% | 3.922% | +0.33% | +0.6 |
| Commutes under 10 minutes | B08303 | 5.132% | 5.140% | +0.16% | +0.4 |
| Leaves for work midnight to 6 a.m. | B08302 | 6.021% | 6.025% | +0.07% | +0.2 |
| Leaves for work 7 to 8 a.m. | B08302 | 11.039% | 11.068% | +0.26% | +0.9 |
| Leaves for work noon to midnight | B08302 | 5.340% | 5.345% | +0.09% | +0.2 |
| In a home someone there owns | B25008 | 66.867% | 66.948% | +0.12% | +0.5 |
| In a mobile home | B25033 | 4.862% | 4.870% | +0.15% | +0.2 |
| Bachelor’s or higher, 25+ | B15003 | 25.560% | 25.613% | +0.21% | +0.7 |
| Master’s highest, 25+ | B15003 | 7.314% | 7.328% | +0.20% | +0.5 |
| High school only, 25+ | B15003 | 17.847% | 17.827% | -0.11% | -0.4 |
| Business degree (first major), 25+ | B15011 | 5.129% | 5.136% | +0.14% | +0.3 |
| Divorced | B12001 | 8.497% | 8.499% | +0.02% | +0.1 |
| Widowed | B12001 | 4.493% | 4.504% | +0.25% | +0.7 |
| Never married, 15+ | B12001 | 28.701% | 28.689% | -0.04% | -0.3 |
| Married two or more times | B12505 | 12.630% | 12.631% | +0.00% | +0.0 |
| Past active duty, 18+ | B21001 | 4.617% | 4.628% | +0.24% | +0.6 |
| Enrolled in school or college | B14001 | 23.808% | 23.808% | +0.00% | +0.0 |
| Enrolled in college or graduate school | B14001 | 6.411% | 6.410% | -0.01% | -0.0 |
| Lived in a different state a year ago | B07003 | 2.104% | 2.095% | -0.46% | -0.5 |
| Born in state of residence | B05002 | 56.509% | 56.498% | -0.02% | -0.2 |
| Manager (civilian) | C24010 | 5.793% | 5.791% | -0.02% | -0.1 |
| Sales job | C24010 | 4.341% | 4.334% | -0.16% | -0.3 |
| Construction or extraction job | C24010 | 2.346% | 2.341% | -0.18% | -0.2 |
| Medicare (civilian, noninstitutional) | B27006 | 18.664% | 18.660% | -0.02% | -0.2 |
| Aged 65 or older | B01001 | 18.007% | 18.008% | +0.00% | +0.0 |

Largest relative gap: 0.46%.
