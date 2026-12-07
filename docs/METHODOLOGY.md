# Methodology and sources

The same text appears on the site under **F4 Method & Sources**. This version adds the working detail.

## Universe
- Mainboard IPOs on NSE and/or BSE, listed from 1 January 2025 to 8 December 2026.
- SME issues, REITs and InvITs are excluded.
- The 50 largest by total issue size (fresh issue plus OFS) were taken from Chittorgarh's yearly mainboard lists.

## Fields and where they come from

| Field | Source | Cross-check |
|---|---|---|
| Issue size, fresh issue / OFS, price band, issue price, market cap at issue, anchor book, BRLMs, listing-day open and close | Chittorgarh IPO page (linked per IPO) | Issue price and overall subscription against the NSE allotment advert. Day-1 close against the Yahoo first close (all 50 within 0.5%). |
| Subscription: overall, QIB, NII, retail | NSE basis-of-allotment advert (`nsearchives.nseindia.com/corporate/ADV_<ISIN>_<date>.pdf`) | The recomputed overall is checked against the advert's printed total. |
| Valuation | Offer document "Basis for Offer Price": price-band advert, BRLM-hosted Basis for Offer Price, or final prospectus | Figures copied as printed, with document and page. |
| Prices, Nifty 50 | Yahoo Finance chart API, labelled as a backup | The refresh refuses to save if any series goes blank or backwards. |

### Subscription definition
- These are bids **before technical rejections**, as tabled in the advert.
- **Overall** is recomputed **excluding anchors**: shares bid ÷ shares reserved across QIB, NII, retail, employee and shareholder quotas. This matches how brokers report it, and makes deals comparable whether or not the advert includes an anchor row.
- **NII** combines the ₹2–10 lakh and above-₹10 lakh buckets.
- For **Belrise** and **BlueStone** the NSE advert is an image-only PDF. The table was transcribed by eye and verified, since shares applied ÷ shares reserved reproduces every printed multiple.
- **NSE** and **NSDL** listed on BSE only. No NSE advert exists, so category subscription is blank.

### Valuation rules
- Only the issuer's P/E at the **upper end of the band** and the **peer P/E** (average, high, low) printed in the offer document are used.
- The RHP itself prints the issuer P/E as a blank [●]. The filled figure is published in the price-band advert and the final prospectus, which is where it comes from here.
- Loss-making issuers are marked **n/m**. Where the document itself discloses another multiple (Zetwerk and Amagi: market cap to revenue), that figure is shown with the document's own label. Nothing is calculated.
- EV/EBITDA is not used anywhere, even where an advert prints it (JSW Cement, Belrise).
- **Not found, left blank (11):** Tenneco Clean Air, Clean Max, Horizon Industrial Parks, Bonfiglioli, LEAP India, Shadowfax, CMPDI, Symbiotec, Lalithaa Jewellery, Kalpataru, Milky Mist. For these, no filled-in document could be retrieved. Each carries a flag on its card.

### One joint RHP
Every BRLM on a deal signs the same red herring prospectus. There is one Basis for Offer Price per IPO, agreed by the whole syndicate, not one valuation per bank. By default the league table splits each deal's issue size equally between its BRLMs, so bank totals add up to the money raised. A toggle shows full credit (every bank credited with the whole deal), which overstates totals.

## Returns
- **Day 1** = listing-day close ÷ issue price − 1, on NSE (BSE for the two BSE-only names).
- **1M / 3M** = the first close on or after the listing date plus 1 or 3 calendar months.
- **Now** = the latest close ÷ issue price − 1.
- **Nifty, same period:** the base is the Nifty 50 close on the session before listing. "vs Nifty" is the IPO return minus the Nifty return, in percentage points.

## The daily refresh (and how it fails)
`scripts/refresh_prices.py` refuses to write anything if any of these happen:
- a symbol can't be fetched
- a series has no closes since listing
- the latest date goes backwards
- any 1M, 3M or Nifty field that was filled would become blank
- any price is zero or negative

When that happens the GitHub Action goes red, and the site keeps the last good data.
