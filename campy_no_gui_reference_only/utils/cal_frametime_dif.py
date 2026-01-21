#!/usr/bin/env python3
"""
Calculate frame time differences between multiple cameras.

Usage:
    python cal_frametime_dif.py <base_dir> [options]
    
Example:
    python cal_frametime_dif.py /home/user/Videos/4cams_videos
    python cal_frametime_dif.py /home/user/Videos/4cams_videos --reference Camera2
"""

import os
import re
import numpy as np
import pandas as pd
import argparse


def discover_camera_dirs(base_dir):
    """
    Discover all directories starting with 'Camera' in the base directory.
    Returns a sorted list of camera directory names (not full paths).
    """
    if not os.path.isdir(base_dir):
        raise RuntimeError(f"Base directory does not exist: {base_dir}")
    
    camera_pattern = re.compile(r'^Camera\d+$')
    camera_dirs = []
    
    for item in os.listdir(base_dir):
        full_path = os.path.join(base_dir, item)
        if os.path.isdir(full_path) and camera_pattern.match(item):
            camera_dirs.append(item)
    
    # Sort by camera number
    def extract_number(name):
        match = re.search(r'\d+', name)
        return int(match.group()) if match else 0
    
    camera_dirs.sort(key=extract_number)
    
    if not camera_dirs:
        raise RuntimeError(f"No 'Camera*' directories found in {base_dir}")
    
    return camera_dirs


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Calculate frame time differences between multiple cameras',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s /home/user/Videos/4cams_videos
  %(prog)s /home/user/Videos/4cams_videos --reference Camera2
  %(prog)s /home/user/Videos/4cams_videos --save-output
  %(prog)s /home/user/Videos/4cams_videos --unit ms
        '''
    )
    
    parser.add_argument('base_dir', type=str,
                        help='Base directory containing Camera* subdirectories with frametimes.npy')
    parser.add_argument('-r', '--reference', type=str, default=None,
                        help='Reference camera (default: first camera detected)')
    parser.add_argument('-s', '--save-output', action='store_true',
                        help='Save detailed frame differences to sync_differences.npy')
    parser.add_argument('-u', '--unit', type=str, default='ms', choices=['us', 'ms', 's'],
                        help='Time unit for display: us (microseconds), ms (milliseconds), s (seconds) (default: us)')
    parser.add_argument('-o', '--output', type=str, default=None,
                        help='Output CSV file path for statistics (optional)')
    
    args = parser.parse_args()
    
    # Validate base directory
    if not os.path.isdir(args.base_dir):
        parser.error(f"Base directory does not exist: {args.base_dir}")
    
    return args


def main():
    """Main function to calculate frame time differences."""
    args = parse_arguments()
    
    base_dir = args.base_dir
    save_output = args.save_output
    time_unit = args.unit
    output_csv = args.output
    
    # Discover camera directories
    print(f"Scanning for camera directories in: {base_dir}")
    camera_dirs = discover_camera_dirs(base_dir)
    n_cameras = len(camera_dirs)
    print(f"Found {n_cameras} camera(s): {camera_dirs}\n")
    
    # Determine reference camera
    if args.reference:
        if args.reference not in camera_dirs:
            print(f"Warning: Reference camera '{args.reference}' not found. Using {camera_dirs[0]} as reference.")
            reference_cam = camera_dirs[0]
        else:
            reference_cam = args.reference
    else:
        reference_cam = camera_dirs[0]
    
    reference_idx = camera_dirs.index(reference_cam)
    print(f"Reference camera: {reference_cam}\n")
    
    # --- Load frametimes.npy for each camera ---
    frame_times = {}
    for cam in camera_dirs:
        npy_path = os.path.join(base_dir, cam, "frametimes.npy")
        
        if not os.path.exists(npy_path):
            raise RuntimeError(f"❌ frametimes.npy not found for {cam}: {npy_path}")
        
        arr = np.load(npy_path)
        
        # Handle different array shapes
        if arr.ndim == 1:
            frame_times[cam] = arr
        elif arr.ndim == 2:
            # Assume timestamps are in row 1 (index 1)
            frame_times[cam] = arr[1]
        else:
            raise RuntimeError(f"❌ Unexpected array shape for {cam}: {arr.shape}")
        
        print(f"{cam}: loaded {len(frame_times[cam])} frames")
    
    # --- Align by the minimum frame count (just in case they differ) ---
    min_frames = min(len(t) for t in frame_times.values())
    print(f"\nUsing first {min_frames} frames for comparison")
    
    # Trim all to equal length
    for cam in camera_dirs:
        frame_times[cam] = frame_times[cam][:min_frames]
    
    # --- Stack timestamps into a 2D array: cams × frames ---
    timestamps = np.vstack([frame_times[cam] for cam in camera_dirs])
    
    # Δt between each camera and the reference
    time_diffs = timestamps - timestamps[reference_idx]
    
    # Convert units if needed
    unit_scale = {'us': 1e-6, 'ms': 1e-3, 's': 1}
    unit_names = {'us': 'μs', 'ms': 'ms', 's': 's'}
    scale = unit_scale[time_unit]
    unit_name = unit_names[time_unit]
    
    time_diffs_scaled = time_diffs * scale
    
    # --- Compute summary statistics ---
    diff_stats = {
        cam: {
            f"mean_diff": np.mean(time_diffs_scaled[i]),
            f"std_diff": np.std(time_diffs_scaled[i]),
            f"max_abs_diff": np.max(np.abs(time_diffs_scaled[i])),
            f"min_diff": np.min(time_diffs_scaled[i]),
            f"max_diff": np.max(time_diffs_scaled[i]),
        }
        for i, cam in enumerate(camera_dirs)
    }
    
    # Display nicely
    df = pd.DataFrame(diff_stats).T
    print(f"\nSynchronization summary (relative to {reference_cam}):")
    print(df.to_string())
    
    # Save to CSV if requested
    if output_csv:
        df.to_csv(output_csv)
        print(f"\n✅ Statistics saved to: {output_csv}")
    
    # --- Optionally save per-frame detailed differences ---
    if save_output:
        output_path = os.path.join(base_dir, "sync_differences.npy")
        np.save(output_path, time_diffs)
        print(f"\n✅ Raw difference array saved to: {output_path}")
        print(f"   Shape: {time_diffs.shape} (cameras × frames)")


if __name__ == "__main__":
    main()
