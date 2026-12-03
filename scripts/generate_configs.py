import csv
import os

# Only foodcollector for now. The other games are commented out.
GAMES = {
    # "pushblockcollab": "data/experiments/configs/pushblockCollab/PushBlockCollab_template.yaml",
    "foodcollector": "data/experiments/configs/foodCollector/foodCollector_template.yaml",
    # "worm": "data/experiments/configs/worm/worm_template.yaml",
}

OUTPUT_DIRS = {
    # "pushblockcollab": "data/experiments/configs/pushblockCollab/PushBlockCollab_generated",
    "foodcollector": "data/experiments/configs/foodCollector/foodCollector_generated",
    # "worm": "data/experiments/configs/worm/worm_generated",
}

CSV_FILE = "data/experiments/experiments.csv"

# False: a config file that already exists is left alone, so configs of runs
# you already did are never changed. True: regenerate everything from the template.
OVERWRITE = False

# placeholder in the template -> (column in experiments.csv, default value)
# default None = the column is required.
# The defaults are the values the template used before these placeholders
# existed, so an older experiments.csv still gives the same configs as before.
PLACEHOLDERS = {
    "PLACEHOLDER_LR":     ("learning_rate", None),
    "PLACEHOLDER_HU":     ("hidden_units", None),
    "PLACEHOLDER_STEPS":  ("max_steps", None),
    "PLACEHOLDER_BS":     ("batch_size", "256"),
    "PLACEHOLDER_BUF":    ("buffer_size", "2048"),
    "PLACEHOLDER_LAYERS": ("num_layers", "1"),
    "PLACEHOLDER_SEED":   ("seed", "-1"),   # -1 = random seed
}

# Other spellings of a column that we accept (the old CSV had a typo)
COLUMN_ALIASES = {
    "hidden_units": ["hidden_unites"],
}


def get_value(row, column, default):
    """Value of a column for this row. Falls back to the default if the column
    is missing or empty. Stops with a clear message if it is required."""
    for name in [column] + COLUMN_ALIASES.get(column, []):
        value = (row.get(name) or "").strip()
        if value:
            return value
    if default is None:
        raise ValueError(f"Run {row.get('run_id')}: column '{column}' is missing or empty in {CSV_FILE}")
    return default


with open(CSV_FILE) as csv_file:
    reader = csv.DictReader(csv_file)
    for row in reader:
        game = row["game"]

        # Skip rows of games that are switched off above
        if game not in GAMES:
            print(f"Skipping run {row['run_id']} (game '{game}' is not active)")
            continue

        with open(GAMES[game]) as template_file:
            template = template_file.read()

        config = template
        for placeholder, (column, default) in PLACEHOLDERS.items():
            value = get_value(row, column, default)
            if placeholder in config:
                config = config.replace(placeholder, value)
            elif value != default:
                # The CSV asks for a value, but the template cannot use it
                print(f"WARNING run {row['run_id']}: '{column}' = {value} is ignored, "
                      f"the template has no {placeholder}")

        if "PLACEHOLDER" in config:
            raise ValueError(f"Run {row['run_id']}: the template still has an unfilled PLACEHOLDER. "
                             f"Add it to PLACEHOLDERS in generate_configs.py")

        output_dir = OUTPUT_DIRS[game]
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"{row['run_id']}.yaml")

        if os.path.exists(output_path) and not OVERWRITE:
            print(f"Exists, kept as it is: {output_path} (set OVERWRITE = True to regenerate)")
            continue

        with open(output_path, "w") as output:
            output.write(config)

        print(f"Created {output_path}")