"""Check which Facebook Pages the saved token can post to. Prints names and
permissions only, never the token itself."""
import os
import sys

import requests

API = "https://graph.facebook.com/v25.0"


def get(path, token, **params):
	r = requests.get(f"{API}/{path}", params={**params, "access_token": token}, timeout=30)
	try:
		return r.json()
	except ValueError:
		return {"error": {"message": r.text[:200]}}


def main():
	tok = os.environ.get("FB_ACCESS_TOKEN", "").strip() or os.environ.get("IG_ACCESS_TOKEN", "").strip()
	if not tok:
		sys.exit("No token is set")
	print("Checking:", "FB_ACCESS_TOKEN" if os.environ.get("FB_ACCESS_TOKEN", "").strip() else "IG_ACCESS_TOKEN")
	me = get("me", tok, fields="id,name")
	print("Token belongs to:", me.get("name"), me.get("id"), me.get("error", ""))
	perms = get("me/permissions", tok)
	granted = sorted(p["permission"] for p in perms.get("data", []) if p.get("status") == "granted")
	print("Permissions:", ", ".join(granted) or perms.get("error"))
	for need in ("pages_show_list", "pages_manage_posts", "pages_read_engagement", "publish_video"):
		print(f"  {need}: {'YES' if need in granted else 'no'}")
	pages = get("me/accounts", tok, fields="id,name,tasks,instagram_business_account{username}")
	if "error" in pages:
		print("Pages: error:", pages["error"].get("message"))
	data = pages.get("data", [])
	print("Pages found:", len(data))
	for p in data:
		ig = (p.get("instagram_business_account") or {}).get("username", "-")
		print(f"  PAGE {p.get('name')} | id {p.get('id')} | linked IG {ig} | tasks {','.join(p.get('tasks', []))}")


if __name__ == "__main__":
	main()
