import argparse
import pandas as pd
import yaml
import json
import logging
import sys
import os
import time
import numpy as np


# ---------------------------
# Setup Logging
# ---------------------------
def setup_logger(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


# ---------------------------
# Write Output JSON
# ---------------------------
def write_output(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)


# ---------------------------
# Main Function
# ---------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--log-file", required=True)

    args = parser.parse_args()

    setup_logger(args.log_file)

    start_time = time.time()

    try:
        # ---------------------------
        # Job Start
        # ---------------------------
        logging.info("Job started")

        # ---------------------------
        # 1. Load + validate config
        # ---------------------------
        if not os.path.exists(args.config):
            raise FileNotFoundError("Config file not found")

        with open(args.config, "r") as f:
            config = yaml.safe_load(f)

        if not isinstance(config, dict):
            raise ValueError("Invalid config structure")

        for key in ["seed", "window", "version"]:
            if key not in config:
                raise ValueError(f"Missing config key: {key}")

        seed = config["seed"]
        window = config["window"]
        version = config["version"]

        np.random.seed(seed)

        logging.info(f"Config loaded: seed={seed}, window={window}, version={version}")

        # ---------------------------
        # 2. Load + validate dataset
        # ---------------------------
        if not os.path.exists(args.input):
            raise FileNotFoundError("Input data file not found")

        if os.stat(args.input).st_size == 0:
            raise ValueError("Input file is empty")

        try:
            df = pd.read_csv(args.input)
        except Exception:
            raise ValueError("Invalid CSV format")

        if df.empty:
            raise ValueError("CSV has no data")

        if "close" not in df.columns:
            raise ValueError("Missing 'close' column")

        logging.info(f"Rows loaded: {len(df)}")

        # ---------------------------
        # 3. Rolling mean
        # ---------------------------
        logging.info("Calculating rolling mean")

        df["rolling_mean"] = df["close"].rolling(window=window).mean()

        # Handle NaN by dropping first window-1 rows
        df = df.dropna()

        # ---------------------------
        # 4. Signal
        # ---------------------------
        logging.info("Generating signals")

        df["signal"] = (df["close"] > df["rolling_mean"]).astype(int)

        # ---------------------------
        # 5. Metrics + timing
        # ---------------------------
        rows_processed = len(df)
        signal_rate = df["signal"].mean()

        latency_ms = int((time.time() - start_time) * 1000)

        logging.info(
            f"Metrics: rows_processed={rows_processed}, "
            f"signal_rate={signal_rate:.4f}, latency_ms={latency_ms}"
        )

        # ---------------------------
        # Success Output
        # ---------------------------
        output = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(float(signal_rate), 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }

        write_output(args.output, output)

        logging.info("Job completed successfully")
        print("✅ Execution completed successfully")

    except Exception as e:
        latency_ms = int((time.time() - start_time) * 1000)

        logging.exception("Job failed due to error")

        error_output = {
            "version": "v1",
            "status": "error",
            "error_message": str(e)
        }

        write_output(args.output, error_output)

        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()