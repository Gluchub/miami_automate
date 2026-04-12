
import requests
import time
import json

token="""
eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpYXQiOjE3NzU4NTEzMTMsIm5iZiI6MTc3NTg1MTMxMywiZXhwIjoxODA3MzkxMzEzLCJkYXRhIjp7IlVTRVJJRCI6IjI4NjI3IiwiUFJPQ09ERSI6IiIsIlBBU1MiOiJLTkFwcm9wZXJ0aWVzMjAyNSIsInF1ZXN0aW9udXNlciI6IldoYXQgaXMgdGhlIG5hbWUgb2YgdGhlIGNvbXBhbnkgb2YgeW91ciBmaXJzdCBqb2I_IiwiYW5zd2VydXNlciI6IlZNd2FyZSIsIlBSSVZJTEVHRSI6bnVsbCwiTkFNRSI6Ikt5bGUiLCJTVVJOQU1FIjoiU29sb21ha2hhIiwiQ09VTlRSWSI6IlVTIiwiU1RBVEUiOiJGbG9yaWRhIiwiQ0lUWSI6Ik1pYW1pIiwiQUREUkVTUyI6IjI4NzMgU1cgMzNyZCBDVCAiLCJIT01FVEVMRVBIT05FIjoiMzA1LTkzNC01MTg1IiwiTU9CSUxFVEVMRVBIT05FIjoiMzA1LTkzNC01MTg1IiwiRU1BSUwiOiJreWxlQGtuYXByb3Bzb2x1dGlvbnMuY29tIiwiQ0NBUkRDTyI6bnVsbCwiQ0NBUkROVU1CRVIiOm51bGwsIlRFU1REQVRFQkVHVUlOIjpudWxsLCJBRkZJTElBVElPTkRBVEUiOiIyMDI1LTAyLTI3IDE2OjQwOjU1IiwiTEFQU1VTUEFZTUVOVCI6bnVsbCwiTGljZW5zZU4iOiIiLCJCcm9rZXJOIjoiIiwibG9naW5fZHQiOiIwIiwibG9naW5fc2Vzc2lvbiI6IiIsInN0YXR1cyI6bnVsbCwidXNlcnR5cGUiOm51bGwsImFjY2VwdCI6bnVsbCwib2ZmaWNlbnVtIjoiIiwiZXhlY3V0aXZlIjpudWxsLCJjYXJkdHlwZSI6bnVsbCwiY2FyZGhvbGRlcm5hbWUiOm51bGwsImNhcmRudW1iZXIiOm51bGwsImV4cGlyYXRpb25kYXRlIjpudWxsLCJjc3ZudW1iZXIiOm51bGwsImJpbGxpbmdhZGRyZXNzIjpudWxsLCJiaWxsaW5nY2l0eSI6bnVsbCwiYmlsbGluZ3N0YXRlIjpudWxsLCJiaWxsaW5nemlwIjpudWxsLCJhbW91bnQiOm51bGwsInppcGNvZGUiOiIzMzEzMyIsInJvdXRpbmdudW1iZXIiOm51bGwsImJhbmthY2NvdW50IjpudWxsLCJpZHByb2QiOm51bGwsInByaWNlcHJvZCI6IjAuMDAiLCJwYXlwcm9jZWVkIjoiTiIsImNhbmNlbCI6Im5vbmUiLCJwYXlkYXRlIjpudWxsLCJwc2V1ZG9uaW1vIjoiIiwidG9hZmZpbGlhdGUiOiJZIiwic3RhdHVzcGF0IjpudWxsLCJzZXRncm91cCI6IjEiLCJzZXRzdGF0ZSI6IjEiLCJwYXlmcmVjdWVuY3kiOiJtIiwicGF5cGFsIjpudWxsLCJkZWZjb3VudHkiOiIxIiwibm90ZXMiOm51bGwsInByaWNlZnVsbCI6Ijk3LjAwIiwicGNpZCI6IjMiLCJvbGQiOiJOIiwicmVmbXVsdGkiOm51bGwsInByb2ZpbWciOiJpbWdcL3Byb2ZpbGVcL3BlcnNvbmFsbm9waG90by5qcGciLCJwcm9mbmFtZSI6bnVsbCwicHJvZmVtYWlsIjpudWxsLCJwcm9mcGhvbmUiOm51bGwsImFib3V0dXMiOm51bGwsImNvbnRhY3R1cyI6bnVsbCwicHJpY2Vjb21tZXJjaWFsIjoiMC4wMCIsImNvbW1lcmNpYWwiOiIyIiwicGxhdGludW1faW52ZXN0IjoiMCIsInByb2Zlc3Npb25hbCI6IjAiLCJjb21wYW55aW1nIjoiaW1nXC9wcm9maWxlXC9jb21wYW55XC9jb21wYW55bm9waG90by5qcGciLCJwcmljZXJlYWx0b3J3ZWIiOiIwLjAwIiwicmVhbHRvcndlYiI6IjAiLCJhZHZlcnJlYWx0b3J3ZWIiOiIwIiwicmVnaXN0ZXJlZCI6IjAiLCJhc2thbGxjb3VudHkiOiIwIiwiaW52ZXN0b3J3ZWIiOiIwIiwibWFzdGVyd2ViIjoiMCIsIm1hc3Rlcl9odG1scyI6bnVsbCwibWFzdGVyX2h0bWxpIjpudWxsLCJjbGVhbmNhY2hlIjoiTiIsImRlZnN0YXRlIjoiMSIsIm1vYmlsZSI6IjAiLCJwcm9kbW9iaWxlIjoiMCIsImlkc3RhdHVzIjoiMyIsImlkdXNlcnR5cGUiOiIxMSIsImFjY2VwdGNvbnRyYWN0IjpudWxsLCJibGFja2xpc3QiOiJOIiwidHJpYWxwcm9mIjpudWxsLCJpZF9zZXNzaW9uX3JlZ2lzdGVyIjoiMTY3MzQxMjYiLCJjb250YWN0cHJlbWl1biI6IjEiLCJpcCI6IjEwNC4xLjIwNi4xNjUiLCJncm91cHNpemUiOiIwIiwiY2FsbCI6IjAiLCJjYWxsRW5hYmxlIjoiMSIsInVzcmlkRmF0aGVyIjpudWxsLCJpZG9yaWciOm51bGwsInZpc2libGUiOiIxIiwic3VwZXJ1c2VyIjoiMCIsImZyZXFQYXlBc3Npc3RhbnQiOiIxIiwiZnJlZUluIjoiMCIsInBvcmNEaXNjQXNzaXN0YW50IjoiMC4wMCIsImJpbGxpbmdncm91cCI6bnVsbH19.lqjt7dGLqObGAZmML4kN21B_WtEwnVPgpyvwrG6FaDk
"""

def extract_data(session, token, county):
    payload = {
        "_dc": int(time.time() * 1000),
        "page": 1,
        "start": 0,
        "limit": 250,
        "filter": json.dumps([
            {"property": "geo.state", "value": "Florida"},
            {"property": "geo.county", "value": county},
            {"property": "searchType", "value": "PR"},
            {"property": "geo.type.code", "value": "01"},
            {"property": "marketvalue.pendes", "value": "P"},
            {"property": "marketvalue.probate", "value": "N"},
            {"property": "marketvalue.lifeestate", "value": "N"},
            {"property": "psummary.forSale", "value": "N"},
            {"operator": "<=", "property": "marketvalue.marketvalue", "value": 450000},
            {"operator": "<=", "property": "marketvalue.debttv", "value": 30},
            {"operator": ">=", "property": "pendes.filedate", "value": "2022-01-01"},
            {"operator": ">=", "property": "mortgage.mtg_amount", "value": 1000}
        ])
    }

    headers = {
        "Authorization": token,
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Accept": "application/json"
    }

    res = session.post("https://api.reifax.com/properties/search", headers=headers, data=payload)
    print(f"API STATUS {county}: {res.status_code}")
    return res.json()


if __name__ == "__main__":
    session = requests.Session()
    data = extract_data(session, token, "Broward")
    print(data)