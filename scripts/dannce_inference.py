#!/usr/bin/env python3
"""
DANNCE Inference Wrapper Script (Standalone CLI Utility)

NOTE: This script is NO LONGER used by the CamPy GUI. The GUI now runs
DANNCE commands directly via QProcess + conda run. This script is kept
as a standalone utility for users who want to run the DANNCE pipeline
from the command line without the GUI.

Two-step DANNCE pipeline:
  1. com-predict <com_config.yaml>   (Center of Mass prediction)
  2. dannce-predict <dannce_config.yaml>  (3D pose prediction)

Communicates progress back to GUI via stdout protocol:
  PROGRESS:current:total:message
  RESULT:key=value

Usage:
    python dannce_inference.py \
        --workdir /path/to/dannce_project \
        --com-config ./configs/com_mouse_config.yaml \
        --dannce-config ./configs/dannce_mouse_config.yaml \
        --video-folder /path/to/recording \
        --gpu-ids 0,1 \
        --max-num-samples 3600
"""

import argparse
import os
import sys
import subprocess
import re
import shutil


def parse_args():
    parser = argparse.ArgumentParser(description="DANNCE Inference Wrapper")
    parser.add_argument("--workdir", required=True,
                        help="Working directory containing io.yaml")
    parser.add_argument("--com-config", required=True,
                        help="Path to COM config YAML (absolute or relative to workdir)")
    parser.add_argument("--dannce-config", required=True,
                        help="Path to DANNCE config YAML (absolute or relative to workdir)")
    parser.add_argument("--video-folder", required=True,
                        help="Path to CamPy recording output folder")
    parser.add_argument("--gpu-ids", default=None,
                        help="GPU device IDs (e.g. '0' or '0,1')")
    parser.add_argument("--max-num-samples", type=int, default=0,
                        help="Override max_num_samples (0 = use config default)")
    return parser.parse_args()


def progress(current, total, message):
    """Print progress in the protocol format"""
    print(f"PROGRESS:{current}:{total}:{message}", flush=True)


def result(key, value):
    """Print result in the protocol format"""
    print(f"RESULT:{key}={value}", flush=True)


def run_command(cmd, workdir, step_name, progress_offset, progress_total):
    """
    Run a shell command and stream its output, parsing progress where possible.

    Args:
        cmd: Command list to execute
        workdir: Working directory for the subprocess
        step_name: Human-readable step name (e.g. "COM Predict")
        progress_offset: Starting progress value for this step
        progress_total: Total progress steps across all steps
    """
    progress(progress_offset, progress_total, f"Starting {step_name}...")
    print(f"[{step_name}] Running: {' '.join(cmd)}", flush=True)

    proc = subprocess.Popen(
        cmd,
        cwd=workdir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # Merge stderr into stdout for unified parsing
        text=True,
        bufsize=1,
    )

    sample_pattern = re.compile(r'(\d+)/(\d+)')  # Match "123/3600" style progress
    last_reported = progress_offset

    for line in iter(proc.stdout.readline, ''):
        line = line.rstrip()
        if not line:
            continue

        # Print raw line for logging
        print(f"[{step_name}] {line}", flush=True)

        # Try to parse sample progress from DANNCE/COM output
        # DANNCE typically prints progress like "Processing sample 100/3600"
        match = sample_pattern.search(line)
        if match:
            current_sample = int(match.group(1))
            total_samples = int(match.group(2))
            # Scale to our progress range
            step_progress = int(progress_offset + (current_sample / max(total_samples, 1)) * (progress_total // 2))
            if step_progress > last_reported:
                last_reported = step_progress
                progress(step_progress, progress_total,
                         f"{step_name}: {current_sample}/{total_samples}")

    return_code = proc.wait()

    if return_code != 0:
        print(f"[{step_name}] Failed with exit code {return_code}", file=sys.stderr, flush=True)
        sys.exit(return_code)

    progress(progress_offset + progress_total // 2, progress_total,
             f"{step_name} completed")
    return return_code


def main():
    args = parse_args()

    workdir = os.path.abspath(args.workdir)

    # Resolve config paths (may be relative to workdir)
    com_config = args.com_config
    if not os.path.isabs(com_config):
        com_config = os.path.join(workdir, com_config)
    com_config = os.path.abspath(com_config)

    dannce_config = args.dannce_config
    if not os.path.isabs(dannce_config):
        dannce_config = os.path.join(workdir, dannce_config)
    dannce_config = os.path.abspath(dannce_config)

    # Verify io.yaml exists
    io_yaml = os.path.join(workdir, 'io.yaml')
    if not os.path.isfile(io_yaml):
        print(f"Error: io.yaml not found in {workdir}", file=sys.stderr)
        sys.exit(1)

    # Set GPU environment variable if specified
    if args.gpu_ids:
        os.environ['CUDA_VISIBLE_DEVICES'] = args.gpu_ids
        print(f"Set CUDA_VISIBLE_DEVICES={args.gpu_ids}", flush=True)

    total_steps = 100  # Simplified: 0-50 for COM, 50-100 for DANNCE

    # ============================================================
    # Step 1: COM Predict
    # ============================================================
    com_cmd = ["com-predict", com_config]

    # Add max_num_samples override if specified
    if args.max_num_samples > 0:
        com_cmd.extend(["--max-num-samples", str(args.max_num_samples)])

    run_command(com_cmd, workdir, "COM Predict", 0, total_steps)

    # ============================================================
    # Step 2: DANNCE Predict
    # ============================================================
    dannce_cmd = ["dannce-predict", dannce_config]

    if args.max_num_samples > 0:
        dannce_cmd.extend(["--max-num-samples", str(args.max_num_samples)])

    run_command(dannce_cmd, workdir, "DANNCE Predict", 50, total_steps)

    # ============================================================
    # Collect results
    # ============================================================
    progress(95, total_steps, "Collecting results...")

    # Parse io.yaml to find output paths
    try:
        import yaml
        with open(io_yaml, 'r') as f:
            io_config = yaml.safe_load(f)

        com_predict_dir = os.path.join(workdir, io_config.get('com_predict_dir', './COM/predict_results/'))
        dannce_predict_dir = os.path.join(workdir, io_config.get('dannce_predict_dir', './DANNCE/predict_results/'))

        result("com_predict_dir", com_predict_dir)
        result("dannce_predict_dir", dannce_predict_dir)
        result("workdir", workdir)
        result("video_folder", args.video_folder)

        # Look for DANNCE output files (save_data_*.mat)
        if os.path.isdir(dannce_predict_dir):
            import glob
            mat_files = glob.glob(os.path.join(dannce_predict_dir, "save_data_*.mat"))
            if mat_files:
                result("dannce_output", mat_files[0])

        # Look for COM output (com3d*.mat)
        if os.path.isdir(com_predict_dir):
            import glob
            com_files = glob.glob(os.path.join(com_predict_dir, "com3d*.mat"))
            if com_files:
                result("com_output", com_files[0])

    except ImportError:
        # yaml not available, just report directories from defaults
        result("com_predict_dir", os.path.join(workdir, "COM", "predict_results"))
        result("dannce_predict_dir", os.path.join(workdir, "DANNCE", "predict_results"))
        result("workdir", workdir)
        result("video_folder", args.video_folder)

    progress(100, total_steps, "Complete")
    print("DANNCE inference pipeline completed successfully.", flush=True)


if __name__ == "__main__":
    main()
