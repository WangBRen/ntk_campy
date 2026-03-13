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
    parser.add_argument('-u', '--unit', type=str, default='us', choices=['us', 'ms', 's'],
                        help='Time unit for display: us (microseconds), ms (milliseconds), s (seconds) (default: us)')
    parser.add_argument('-o', '--output', type=str, default=None,
                        help='Output CSV file path for statistics (optional)')
    
    args = parser.parse_args()
    
    # Validate base directory
    if not os.path.isdir(args.base_dir):
        parser.error(f"Base directory does not exist: {args.base_dir}")
    
    return args


def _infer_time_unit_scale(reference_timestamps: np.ndarray) -> float:
    """
    Infer the base unit of timestamps and return a scale to seconds.
    Returns the multiplier to convert to seconds.
    """
    if reference_timestamps.size < 2:
        return 1.0
    median_delta = float(np.median(np.diff(reference_timestamps)))
    # Heuristic: assume microseconds if deltas are large
    if median_delta > 1000:
        return 1e-6  # microseconds -> seconds
    if median_delta > 1:
        return 1e-3  # milliseconds -> seconds
    return 1.0  # seconds


def _align_diffs_by_nearest(reference_ts: np.ndarray, target_ts: np.ndarray) -> np.ndarray:
    """
    For each reference timestamp, find nearest timestamp in target and return diffs.
    Assumes timestamps are sorted ascending.
    """
    if reference_ts.size == 0 or target_ts.size == 0:
        return np.array([])
    idxs = np.searchsorted(target_ts, reference_ts)
    idxs = np.clip(idxs, 1, len(target_ts) - 1)
    left = target_ts[idxs - 1]
    right = target_ts[idxs]
    choose_left = np.abs(reference_ts - left) <= np.abs(right - reference_ts)
    nearest = np.where(choose_left, left, right)
    return nearest - reference_ts


def calculate_sync_statistics(base_dir: str, reference: str = None, time_unit: str = 'ms') -> dict:
    """
    Calculate synchronization statistics for multiple cameras.
    
    Args:
        base_dir: Base directory containing Camera* subdirectories with frametimes.npy
        reference: Reference camera name (default: first camera detected)
        time_unit: Time unit for results ('us', 'ms', or 's')
    
    Returns:
        Dictionary containing:
            - 'success': bool
            - 'camera_dirs': list of camera directory names
            - 'reference_camera': name of reference camera
            - 'min_frames': number of frames used for comparison
            - 'statistics': dict mapping camera name to statistics dict
            - 'unit': time unit used
            - 'error': error message (if success is False)
    """
    try:
        # Discover camera directories
        camera_dirs = discover_camera_dirs(base_dir)
        n_cameras = len(camera_dirs)
        
        if n_cameras == 0:
            return {
                'success': False,
                'error': f"No Camera* directories found in {base_dir}"
            }
        
        if n_cameras == 1:
            return {
                'success': False,
                'error': "Only one camera found. Synchronization validation requires at least 2 cameras."
            }
        
        # Determine reference camera
        if reference:
            if reference not in camera_dirs:
                reference_cam = camera_dirs[0]
            else:
                reference_cam = reference
        else:
            reference_cam = camera_dirs[0]
        
        reference_idx = camera_dirs.index(reference_cam)
        
        # --- Load frametimes.npy for each camera ---
        frame_times = {}
        for cam in camera_dirs:
            npy_path = os.path.join(base_dir, cam, "frametimes.npy")
            
            if not os.path.exists(npy_path):
                return {
                    'success': False,
                    'error': f"frametimes.npy not found for {cam}: {npy_path}"
                }
            
            arr = np.load(npy_path)
            
            # Handle different array shapes
            if arr.ndim == 1:
                frame_times[cam] = arr
            elif arr.ndim == 2:
                # Assume timestamps are in row 1 (index 1)
                frame_times[cam] = arr[1]
            else:
                return {
                    'success': False,
                    'error': f"Unexpected array shape for {cam}: {arr.shape}"
                }
        
        # --- Normalize timestamps to seconds (infer base unit) ---
        reference_ts = frame_times[camera_dirs[reference_idx]]
        to_seconds_scale = _infer_time_unit_scale(reference_ts)
        for cam in camera_dirs:
            frame_times[cam] = frame_times[cam] * to_seconds_scale
        
        # --- Determine common time window to avoid skew from different start/stop times ---
        min_common = max(float(np.min(frame_times[cam])) for cam in camera_dirs)
        max_common = min(float(np.max(frame_times[cam])) for cam in camera_dirs)
        reference_ts = frame_times[camera_dirs[reference_idx]]
        reference_mask = (reference_ts >= min_common) & (reference_ts <= max_common)
        reference_ts = reference_ts[reference_mask]
        min_frames = int(reference_ts.size)
        
        # --- Align by nearest timestamps for each camera ---
        time_diffs = []
        for cam in camera_dirs:
            if cam == camera_dirs[reference_idx]:
                diffs = np.zeros_like(reference_ts)
            else:
                diffs = _align_diffs_by_nearest(reference_ts, frame_times[cam])
            time_diffs.append(diffs)
        
        time_diffs = np.vstack(time_diffs)
        
        # Convert units if needed (timestamps are in seconds)
        unit_scale = {'us': 1e6, 'ms': 1e3, 's': 1}
        unit_names = {'us': 'μs', 'ms': 'ms', 's': 's'}
        scale = unit_scale[time_unit]
        unit_name = unit_names[time_unit]
        
        time_diffs_scaled = time_diffs * scale
        
        # --- Compute summary statistics ---
        statistics = {}
        for i, cam in enumerate(camera_dirs):
            statistics[cam] = {
                'mean_diff': float(np.mean(time_diffs_scaled[i])),
                'std_diff': float(np.std(time_diffs_scaled[i])),
                'max_abs_diff': float(np.max(np.abs(time_diffs_scaled[i]))),
                'min_diff': float(np.min(time_diffs_scaled[i])),
                'max_diff': float(np.max(time_diffs_scaled[i])),
            }
        
        return {
            'success': True,
            'camera_dirs': camera_dirs,
            'reference_camera': reference_cam,
            'min_frames': int(min_frames),
            'statistics': statistics,
            'unit': unit_name,
            'n_cameras': n_cameras
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f"Error calculating synchronization: {str(e)}"
        }


def main():
    """Main function to calculate frame time differences."""
    args = parse_arguments()
    
    base_dir = args.base_dir
    save_output = args.save_output
    time_unit = args.unit
    output_csv = args.output
    
    # Call the core calculation function
    result = calculate_sync_statistics(base_dir, args.reference, time_unit)
    
    if not result['success']:
        print(f"❌ Error: {result['error']}")
        return
    
    # Display results
    print(f"Scanning for camera directories in: {base_dir}")
    print(f"Found {result['n_cameras']} camera(s): {result['camera_dirs']}\n")
    print(f"Reference camera: {result['reference_camera']}\n")
    
    # Load frame counts for display
    for cam in result['camera_dirs']:
        npy_path = os.path.join(base_dir, cam, "frametimes.npy")
        arr = np.load(npy_path)
        frame_count = arr.shape[1] if arr.ndim == 2 else len(arr)
        print(f"{cam}: loaded {frame_count} frames")
    
    print(f"\nUsing first {result['min_frames']} frames for comparison")
    
    # Display statistics
    df = pd.DataFrame(result['statistics']).T
    print(f"\nSynchronization summary (relative to {result['reference_camera']}):")
    print(df.to_string())
    
    # Save to CSV if requested
    if output_csv:
        df.to_csv(output_csv)
        print(f"\n✅ Statistics saved to: {output_csv}")
    
    # --- Optionally save per-frame detailed differences ---
    if save_output:
        # Reload for saving (we don't return raw diffs from the function)
        camera_dirs = result['camera_dirs']
        reference_cam = result['reference_camera']
        reference_idx = camera_dirs.index(reference_cam)
        
        frame_times = {}
        for cam in camera_dirs:
            npy_path = os.path.join(base_dir, cam, "frametimes.npy")
            arr = np.load(npy_path)
            if arr.ndim == 1:
                frame_times[cam] = arr
            elif arr.ndim == 2:
                frame_times[cam] = arr[1]
        
        min_frames = result['min_frames']
        for cam in camera_dirs:
            frame_times[cam] = frame_times[cam][:min_frames]
        
        timestamps = np.vstack([frame_times[cam] for cam in camera_dirs])
        time_diffs = timestamps - timestamps[reference_idx]
        
        output_path = os.path.join(base_dir, "sync_differences.npy")
        np.save(output_path, time_diffs)
        print(f"\n✅ Raw difference array saved to: {output_path}")
        print(f"   Shape: {time_diffs.shape} (cameras × frames)")


if __name__ == "__main__":
    main()
