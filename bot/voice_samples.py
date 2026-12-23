"""Sample Reels with each voice option, so the page owner can listen and pick.
Run by .github/workflows/voice_samples.yml; files go to samples/."""
import os
import shutil

from . import market_data, reel
from .main import ROOT, load_cfg, target_day

OPTIONS = [("1_Swara_female_with_music", "swara", True),
		   ("2_Madhur_male_with_music", "madhur", True),
		   ("3_Swara_female_no_music", "swara", False)]


def main():
	cfg = load_cfg()
	day = target_day()
	data = market_data.build(cfg, day, wait=False)
	if data is None:
		raise SystemExit(f"No market data for {day}")
	out = ROOT / "samples"
	shutil.rmtree(out, ignore_errors=True)
	for label, who, with_music in OPTIONS:
		folder = out / label
		folder.mkdir(parents=True)
		reel.make({**cfg, "reel_voice": who, "reel_music": with_music}, data, folder)
		(folder / "story.jpg").unlink(missing_ok=True)
		print(f"{label}: ready")


if __name__ == "__main__":
	os.environ.setdefault("NO_WAIT", "1")
	main()
