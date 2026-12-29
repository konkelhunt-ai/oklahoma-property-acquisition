# Independent Oklahoma intake

[Workflow runs](https://github.com/konkelhunt-ai/oklahoma-property-acquisition/actions/workflows/ok-intake.yml) · [Dashboard](https://docs.google.com/spreadsheets/d/1vbgqFm_tygMJ545DbQU8vY_RaJr8IbSQG7_PMqmBNdQ/edit#gid=912536250)

GitHub Actions runs ok_intake.py at 10:43 and 19:43 UTC, on manual dispatch and on changes to the script, its tests or its workflow on main. Scheduled starts can be delayed. The job runs without a local Chrome session or chat. It uses the existing GOOGLE_SERVICE_ACCOUNT_JSON Actions secret and requires spreadsheet editor access. Never paste credentials into the repository.

## Daily review

1. Check 12 RUN LOG for the latest run ID, time in Chicago, source results and gaps. Expect 21 checks per finished pass. An empty result does not establish that a county has no filings or sales.
2. Filter 11 INDEPENDENT INTAKE by county and case. Review dated status changes first. Verify recalls, legal descriptions, minimums and sale dates against the county. Keep separate lots distinct. Cross-check 04 and 05 before using 03. The queue stores distinct observations, so a repeat of an earlier status may leave no new row. Never use row order as proof of current status.
3. Review publication links against the docket and land records. Treat tax links as documents to inspect. Check notice dates, the relevant year, parcel and current availability. Do not infer an active foreclosure or amount owed from publication alone.
4. Record review decisions in column L. Keep A through K intact. Review decisions here do not authorize messaging or bidding.

## Coverage and recovery

The regional sampler checks the displayed Tulsa report and rendered sheriff pages for Creek, Lincoln, Muskogee, Pawnee and Wagoner. It looks for tax document links in 12 county pages and checks one public notice index page per paper for Rogers, Muskogee and Payne, reading at most 12 untracked links per paper. It does not solve verification challenges, enumerate every newspaper page, open tax attachments, perform title review, collect phone numbers, approve bids or send messages.

The older Creek workflow, Apps Script triggers and research tasks remain separate. This job only appends to sheets 11 and 12. It checks headers, writes raw values and rereads the ranges. If a run fails, inspect the failed step and the last log entries. Restore missing headers or correct access as appropriate. Use Run workflow on main to retry. Existing observation keys prevent re-adding identical records. To pause only this job use Disable workflow on Independent Oklahoma intake.

Run the offline checks with `python -m unittest -v test_ok_intake`. The production fetch also needs requirements.txt and Playwright Chromium.
