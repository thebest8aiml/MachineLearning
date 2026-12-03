from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest

"""
Test suite for the clean_csv.py script.
"""

from .. import clean_csv


TEST_DATA: str = """id,run_id,episode_id,agentID,currtime,date,final_reward
0,run_01,1,0,00:00:10,2024-01-01,1
1,run_01,1,1,00:00:12,2024-01-01,0
2,run_01,2,0,00:00:20,2024-01-01,2
3,run_01,2,1,00:00:22,2024-01-01,1
4,run_02,1,0,00:00:05,2024-01-02,0.1
5,run_02,1,1,00:00:07,2024-01-02,0.2
6,run_02,2,0,00:00:15,2024-01-02,0.3
7,run_02,2,1,00:00:17,2024-01-02,0.4
"""

def test_main(tmp_path: Path):
	inp_f = tmp_path / "input.csv"
	out_f = tmp_path / "output.csv"
	inp_f.write_text(TEST_DATA)
	clean_csv.main(str(inp_f), str(out_f))

	# Check that the output file exists and has the expected number of rows
	assert out_f.exists()
	df_out = pd.read_csv(out_f)

	# There should be 2 runs in the output
	assert len(df_out) == 2

	# Check that the run_ids are as expected
	assert set(df_out["run_id"]) == {"run_01", "run_02"}

	# Check that there are 4 records in each run (2 episodes with 2 agents each)
	assert df_out.loc[df_out["run_id"] == "run_01", "n_rows"].values[0] == 4
	assert df_out.loc[df_out["run_id"] == "run_02", "n_rows"].values[0] == 4

	# Check that the training time is the last currtime in each run
	assert df_out.loc[df_out["run_id"] == "run_01", "training_time_sec"].values[0] == 22
	assert df_out.loc[df_out["run_id"] == "run_02", "training_time_sec"].values[0] == 17

	# Check that the final_reward_max and final_reward_mean are as expected
	assert df_out.loc[df_out["run_id"] == "run_01", "final_reward_max"].values[0] == 2
	assert df_out.loc[df_out["run_id"] == "run_02", "final_reward_mean"].values[0] == pytest.approx(0.25)


def test_timespan_to_seconds():
	# Test various valid timespan formats
	assert clean_csv.timespan_to_seconds("1.02:03:04") == 1 * 86400 + 2 * 3600 + 3 * 60 + 4
	assert clean_csv.timespan_to_seconds("02:03:04") == 2 * 3600 + 3 * 60 + 4
	assert clean_csv.timespan_to_seconds("00:00:00") == 0

	# Test variants
	assert clean_csv.timespan_to_seconds("") != clean_csv.timespan_to_seconds("00:00:00")
	assert clean_csv.timespan_to_seconds("0:0:0") == clean_csv.timespan_to_seconds("00:00:00")
	assert clean_csv.timespan_to_seconds("0:0:0.000") == clean_csv.timespan_to_seconds("00:00:00")
	assert clean_csv.timespan_to_seconds("0:65:0") == clean_csv.timespan_to_seconds("01:05:00")

	# Test Not-a-Time and other NaN/None inputs
	assert math.isnan(clean_csv.timespan_to_seconds(pd.NaT))
	assert math.isnan(clean_csv.timespan_to_seconds(None))
	assert math.isnan(clean_csv.timespan_to_seconds(""))

	# Test invalid formats
	assert math.isnan(clean_csv.timespan_to_seconds("invalid"))
	assert math.isnan(clean_csv.timespan_to_seconds(object()))
