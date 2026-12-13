# Daily Market Post (Instagram)

Har trading day (Somvar-Shukravar) 3:45 PM ke baad apne aap:

1. Yahoo Finance se NSE/BSE closing data leta hai: Nifty 50, Sensex, Bank Nifty, 11 sector indices, aur har index ke saare shares
2. 5 alag photos banata hai: Market overview, Nifty 50, Sensex, Bank Nifty, Sectors
3. Har photo ka apna Hinglish caption + 5 hashtags likhta hai (Instagram ab 5 se zyada hashtags allow nahi karta)
4. Instagram par 5 alag posts karta hai, har post ke beech 2 minute ka gap

Beech mein koi post fail ho jaye to workflow dobara chalao: jo posts ho chuki hain woh dobara nahi hongi, sirf baaki wali jayengi.

Market holiday ho to kuch post nahi hota. Data adhoora ya galat lage (jaise index 15% se zyada hile) to bhi post nahi hota, aur GitHub aapko email karta hai.

## Kya badalna hai
`config.yaml`: brand naam, Instagram handle, har post ke hashtags, posts ke beech ka gap, sectors.
`stocks.yaml`: Sensex ki list, aur Nifty 50 / Bank Nifty ki backup list.

Post ka time badalna ho to `.github/workflows/daily_post.yml` mein `cron: "15 10 * * 1-5"` badlo.
Ye UTC time hai: India time = UTC + 5:30. Jaise 4:00 PM ke liye `"30 10 * * 1-5"`.

## Secrets (GitHub > Settings > Secrets and variables > Actions)
- `IG_ACCESS_TOKEN` - Instagram token (zaroori)
- `GH_PAT` - GitHub token jisse Instagram token har Somvar apne aap renew hota hai (recommended)

## Files
- `bot/market_data.py`, `bot/market_lists.py` - data lana aur check karna
- `bot/text.py`, `bot/captions.py` - Hinglish pointers aur captions
- `bot/slides.py`, `bot/page_*.py`, `bot/slide_pages.py` - photos banana
- `bot/instagram.py` - Instagram par post karna
- `posts/<date>/` - har din ki 5 photos, har photo ka caption (.txt) aur posts ke links (published.json)

Sirf jaankari ke liye content. Investment advice nahi.
