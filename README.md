# Product data quality audit

**Which stock codes should a catalogue team investigate first?** Ten codes account for 2,845 of the 6,604 sales lines with a description different from the most common one for that code. Reviewing those ten codes first covers **43.1%** of the flagged lines.

This case study uses a public retail dataset. The findings do not describe the performance of any employer or client.

## Findings

| Check | Result |
| --- | ---: |
| Invoice lines in the source workbook | 541,909 |
| Lines with a blank product description, before filtering | 1,454 |
| Priced sales lines included in the label comparison | 530,104 |
| Distinct stock codes compared | 3,922 |
| Codes with more than one normalised description | 212 |
| Lines with an alternative description | 6,604 |

| Stock code | Most common label | Example alternative | Lines with other labels |
| --- | --- | --- | ---: |
| 22197 | POPCORN HOLDER | SMALL POPCORN HOLDER | 597 |
| 23203 | JUMBO BAG VINTAGE DOILY | JUMBO BAG DOILEY PATTERNS | 525 |
| 23209 | LUNCH BAG VINTAGE DOILY | LUNCH BAG DOILEY PATTERN | 506 |

**Review recommendation.** Check code 22197 against the catalogue and product specifications before merging labels. “Small” may identify a size variant. In contrast, “DOILY” and “DOILEY” suggest a spelling issue. Check the history of each label and retain source evidence before making a correction. These flags measure review opportunities, not confirmed errors or time savings.

## Reproduce or explore

1. Open [review.csv](review.csv) to see the full queue sorted by the number of alternative-label lines. Filter Status to Review. Each row represents one stock code.
2. Extract the whole project before opening [Catalog.pbip](Catalog/Catalog.pbip) in a version of Power BI Desktop that supports PBIP and PBIR. Refresh the data to load the embedded Power Query snapshot. The report has five KPI cards, a top-ten bar chart and a review table. The snapshot requires no file path or online connection.
3. Run `python check.py` to compare the embedded snapshot against the CSV, calculate the headline metrics in SQLite and check the visual field references. The project files passed Microsoft schema checks. Opening the report and running DAX in Power BI Desktop remain untested.

To rebuild from the original workbook with Python 3.10 or later, run these commands from the extracted directory.

```sh
python -m pip install openpyxl
python audit.py
python build.py
python check.py
```

The audit downloads the original UCI archive on the first run. The report includes aggregated product descriptions and counts only. The scripts leave the source workbook unchanged.

## Method

Count blank descriptions on the full source first. For name comparisons, exclude missing codes or descriptions, cancellation invoices, nonpositive quantities and nonpositive prices. Some inventory adjustments contain operational notes in place of descriptions. Normalise case and whitespace while preserving punctuation, model numbers and size words.

Group by stock code. Select the most frequent normalised description, breaking frequency ties alphabetically. For each code, subtract the number of occurrences of that description from all qualifying lines. Rank by this difference in descending order, then by code. Priority ranks are fixed at refresh. The top-ten share is the sum of these differences for ranks 1 to 10 divided by their sum across all codes.

The most common label is a comparison baseline. Product renames, stock-code reuse, repeated invoice rows and service lines can influence the rankings. Each invoice line counts once, regardless of quantity.

## Source

Daqing Chen (2015), [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transactions run from 1 December 2010 to 9 December 2011. The included extracts filter, normalise, group and rank the original data.
