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
	assert clean_csv.timespan_to_seconds("02:03:04") == 2 * 3600 + 3 * 60 + 4
	assert clean_csv.timespan_to_seconds("1.02:03:04") == 1 * 86400 + 2 * 3600 + 3 * 60 + 4
	assert clean_csv.timespan_to_seconds("00:00:00") == 0
	assert clean_csv.timespan_to_seconds("1.99:59:59") == 1 * 86400 + 99 * 3600 + 59 * 60 + 59
	assert clean_csv.timespan_to_seconds("00:00:00.123") == pytest.approx(0.123)
	assert clean_csv.timespan_to_seconds("1.00:00:00.456") == pytest.approx(86400.456)

	# Check that all outputs are of the float type
	assert isinstance(clean_csv.timespan_to_seconds("1.02:03:04"), float)
	assert isinstance(clean_csv.timespan_to_seconds("02:03:04"), float)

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
	assert math.isnan(clean_csv.timespan_to_seconds("1.00:1.00:1.00"))
	assert math.isnan(clean_csv.timespan_to_seconds("00:00:00:00"))

	# Test how weird inputs are handled
	assert math.isnan(clean_csv.timespan_to_seconds(123.456))
	assert math.isnan(clean_csv.timespan_to_seconds("123.456"))
	assert math.isnan(clean_csv.timespan_to_seconds("123:456"))


@pytest.mark.parametrize("prefix", ["run_", "experiment_", "test_"])
def test_clean_applies_prefix_when_run_id_is_missing(prefix: str):
	input_dataframe = pd.DataFrame({
		"session": [0, 0, 1],
		"date": ["2024-01-01", "2024-01-01", "2024-01-02"],
	})

	output_dataframe = clean_csv.clean(input_dataframe, prefix=prefix)

	assert output_dataframe["run_id"].tolist() == [f"{prefix}1", f"{prefix}2"]
	assert output_dataframe["n_rows"].tolist() == [2, 1]


@pytest.mark.parametrize(
	"input_dataframe, expected_run_ids, expected_n_rows",
	[
		pytest.param(
			pd.DataFrame({
				"session": [0, 0, 1],
				"run_id": ["run_a", "run_a", "run_b"],
				"date": ["2024-01-01", "2024-01-01", "2024-01-02"],
				"agentID": [0, 1, 0],
				"currtime": [10.0, 12.0, 5.0],
				"final_reward": [0.1, 0.3, 1.0],
			}),
			["run_a", "run_b"],
			[2, 1],
			id="two-runs-with-run-ids",
		),
		pytest.param(
			pd.DataFrame({
				"session": [2, 1, 2],
				"run_id": ["later", "first", "later"],
				"date": ["2024-01-02", "2024-01-01", "2024-01-02"],
				"currtime": [3.0, 5.0, 7.0],
			}),
			["first", "later"],
			[1, 2],
			id="sorted-sessions",
		),
	],
)
def test_clean_summarises_different_dataframes(
	input_dataframe: pd.DataFrame,
	expected_run_ids: list[str],
	expected_n_rows: list[int],
):
	output_dataframe = clean_csv.clean(input_dataframe)

	assert output_dataframe["run_id"].tolist() == expected_run_ids
	assert output_dataframe["n_rows"].tolist() == expected_n_rows
