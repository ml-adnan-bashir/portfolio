"""Read-only live counter health probe. Never inserts synthetic visit records."""
import json
import sys
from urllib.request import Request, urlopen

URL = "https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site/visits"
ORIGIN = "https://ml-adnan-bashir.github.io"
try:
    with urlopen(Request(URL, headers={"Origin": ORIGIN, "Accept": "application/json", "Cache-Control": "no-cache"}), timeout=12) as response:
        data = json.load(response)
        cors = response.headers.get("Access-Control-Allow-Origin")
        total = data.get("total")
        if type(total) is not int or total < 0:
            raise ValueError("Unexpected counter response")
        if cors not in (ORIGIN, "*"):
            raise ValueError("Public origin is not permitted by CORS")
        print(f"Live counter read verified: total={total}; CORS={cors}")
except Exception as error:
    print("::warning::Live counter endpoint could not be verified: " + str(error))
    sys.exit(1)
