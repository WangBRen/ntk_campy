#!/usr/bin/env python3
"""
Merge multiple camera videos into composite frames with grid layout.
Optimized version with multiprocessing and efficient I/O.

Usage:
    python merge_videos_to_frames.py <base_dir> [options]
    
Example:
    python merge_videos_to_frames.py /home/user/Videos/pylon_videos_5ms -o frames -i 30
"""

import cv2
import numpy as np
import os
import re
import argparse
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from multiprocessing import cpu_count
import queue
from threading import Thread
import time

# 👉 Default rotation degrees for cameras (angles must be multiples of 90)
# These will be applied in order of camera discovery
DEFAULT_ROTATE_ANGLES = [0, 0, 0, 0]

# 👉 Default parameter: save every N-th frame
DEFAULT_INTERVAL = 30  # Example: save 1 out of every 30 frames; set to 1 to save all


def rotate_frame(frame, angle):
    """Rotate frame clockwise by the given angle (degrees). Optimized for 90° multiples."""
    if angle == 0:
        return frame
    elif angle == 90:
        return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    elif angle == 180:
        return cv2.rotate(frame, cv2.ROTATE_180)
    elif angle == 270:
        return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
    else:
        h, w = frame.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
        return cv2.warpAffine(frame, M, (w, h))


def process_and_save_frame(frame_data):
    """
    Process a single frame set and save to disk.
    This function is designed to run in a separate process.
    
    Args:
        frame_data: tuple of (frames_list, rotate_angles, output_path, img_format, quality)
    
    Returns:
        tuple of (frame_idx, success, processing_time)
    """
    frames, rotate_angles, output_path, img_format, quality = frame_data
    start_time = time.time()
    
    try:
        # Merge frames into grid
        merged = merge_frames_grid(frames, rotate_angles)
        
        # Save with appropriate quality settings
        if img_format == 'jpg':
            cv2.imwrite(output_path, merged, [cv2.IMWRITE_JPEG_QUALITY, quality])
        elif img_format == 'png':
            # PNG compression level (0-9, higher = slower but smaller)
            compression = 1 if quality >= 95 else 3
            cv2.imwrite(output_path, merged, [cv2.IMWRITE_PNG_COMPRESSION, compression])
        else:
            cv2.imwrite(output_path, merged)
        
        processing_time = time.time() - start_time
        return (output_path, True, processing_time)
    except Exception as e:
        processing_time = time.time() - start_time
        return (output_path, False, processing_time)


def discover_camera_dirs(base_dir):
    """
    Discover all directories starting with 'Camera' in the base directory.
    Returns a sorted list of camera directory paths.
    """
    if not os.path.isdir(base_dir):
        raise RuntimeError(f"Base directory does not exist: {base_dir}")
    
    camera_pattern = re.compile(r'^Camera\d+$')
    camera_dirs = []
    
    for item in os.listdir(base_dir):
        full_path = os.path.join(base_dir, item)
        if os.path.isdir(full_path) and camera_pattern.match(item):
            camera_dirs.append((item, full_path))
    
    # Sort by camera number
    def extract_number(name):
        match = re.search(r'\d+', name)
        return int(match.group()) if match else 0
    
    camera_dirs.sort(key=lambda x: extract_number(x[0]))
    
    if not camera_dirs:
        raise RuntimeError(f"No 'Camera*' directories found in {base_dir}")
    
    return [path for name, path in camera_dirs]


def merge_frames_grid(frames, rotate_angles, target_size=None):
    """
    Merge N BGR frames into a grid layout. Optimized version.
    Each frame is rotated according to the corresponding rotate_angles list.
    Grid layout:
      - 1 camera: 1×1
      - 2 cameras: 1×2 (horizontal)
      - 3-4 cameras: 2×2
      - 5-6 cameras: 2×3
      - 7-9 cameras: 3×3
      - etc.
    
    Args:
        frames: List of BGR frames
        rotate_angles: List of rotation angles
        target_size: Optional tuple (width, height) to resize individual frames to
    """
    n_cameras = len(frames)
    
    # Pad rotate_angles if needed
    if len(rotate_angles) < n_cameras:
        rotate_angles = list(rotate_angles) + [0] * (n_cameras - len(rotate_angles))
    
    # Rotate frames (only if needed)
    rotated = [rotate_frame(f, a) if a != 0 else f 
               for f, a in zip(frames, rotate_angles[:n_cameras])]
    
    # Determine target size for individual frames
    if target_size is None:
        h = min(f.shape[0] for f in rotated)
        w = min(f.shape[1] for f in rotated)
    else:
        w, h = target_size
    
    # Resize frames - use INTER_LINEAR for speed (faster than INTER_AREA)
    resized = [cv2.resize(f, (w, h), interpolation=cv2.INTER_LINEAR) 
               if f.shape[0] != h or f.shape[1] != w else f 
               for f in rotated]
    
    # Calculate grid dimensions
    if n_cameras == 1:
        return resized[0]
    elif n_cameras == 2:
        return np.hstack((resized[0], resized[1]))
    else:
        # Calculate rows and columns for grid
        cols = int(np.ceil(np.sqrt(n_cameras)))
        rows = int(np.ceil(n_cameras / cols))
        
        # Pad with black frames if needed
        total_slots = rows * cols
        if len(resized) < total_slots:
            black_frame = np.zeros((h, w, 3), dtype=resized[0].dtype)
            resized.extend([black_frame] * (total_slots - len(resized)))
        
        # Create grid using pre-allocated array for efficiency
        grid_height = rows * h
        grid_width = cols * w
        grid = np.zeros((grid_height, grid_width, 3), dtype=resized[0].dtype)
        
        for idx, frame in enumerate(resized[:total_slots]):
            row_idx = idx // cols
            col_idx = idx % cols
            y_start = row_idx * h
            y_end = y_start + h
            x_start = col_idx * w
            x_end = x_start + w
            grid[y_start:y_end, x_start:x_end] = frame
        
        return grid


def save_frame(path, frame):
    """Asynchronously save one frame to disk."""
    cv2.imwrite(path, frame)


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Merge multiple camera videos into composite frames',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s /home/user/Videos/pylon_videos_5ms
  %(prog)s /home/user/Videos/pylon_videos_5ms -o output_frames -i 10
  %(prog)s /path/to/videos -o frames -i 1 -v 0.mp4 -r 0 90 180 270
        '''
    )
    
    parser.add_argument('base_dir', type=str,
                        help='Base directory containing Camera* subdirectories')
    parser.add_argument('-o', '--output', type=str, default='frames',
                        help='Output directory for merged frames (default: frames)')
    parser.add_argument('-i', '--interval', type=int, default=DEFAULT_INTERVAL,
                        help=f'Save every N-th frame (default: {DEFAULT_INTERVAL})')
    parser.add_argument('-v', '--video', type=str, default='0.mp4',
                        help='Video filename in each Camera directory (default: 0.mp4)')
    parser.add_argument('-r', '--rotate', type=int, nargs='+', default=DEFAULT_ROTATE_ANGLES,
                        help='Rotation angles for each camera in degrees (default: 0 0 0 0)')
    parser.add_argument('-f', '--format', type=str, default='png', choices=['png', 'jpg'],
                        help='Output image format (default: png)')
    parser.add_argument('-q', '--quality', type=int, default=95,
                        help='Output quality for JPEG (1-100) or PNG compression (default: 95)')
    parser.add_argument('-j', '--jobs', type=int, default=None,
                        help=f'Number of parallel jobs (default: auto = {cpu_count()})')
    parser.add_argument('--no-multiprocessing', action='store_true',
                        help='Disable multiprocessing (use threading only)')
    parser.add_argument('--buffer-size', type=int, default=50,
                        help='Frame buffer size for parallel processing (default: 50)')
    parser.add_argument('--use-seeking', action='store_true',
                        help='Use frame seeking to skip frames (faster but may be less accurate for some codecs)')
    parser.add_argument('--no-seeking', action='store_true',
                        help='Disable frame seeking, read all frames (slower but more reliable)')
    
    args = parser.parse_args()
    
    # Validate base directory
    if not os.path.isdir(args.base_dir):
        parser.error(f"Base directory does not exist: {args.base_dir}")
    
    # Validate interval
    if args.interval < 1:
        parser.error("Interval must be at least 1")
    
    return args


def main():
    """Main function to merge videos from multiple cameras. Optimized with parallel processing."""
    args = parse_arguments()
    
    base_dir = args.base_dir
    output_dir = args.output
    interval = args.interval
    video_filename = args.video
    rotate_angles = args.rotate
    img_format = args.format
    quality = args.quality
    n_jobs = args.jobs if args.jobs else cpu_count()
    use_multiprocessing = not args.no_multiprocessing
    buffer_size = args.buffer_size
    
    # Determine if frame seeking should be used
    # Auto-enable seeking if interval > 5 (significant speedup potential)
    if args.no_seeking:
        use_seeking = False
    elif args.use_seeking:
        use_seeking = True
    else:
        # Auto-enable for intervals > 5
        use_seeking = interval > 5
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Discover camera directories
    print(f"Scanning for camera directories in: {base_dir}")
    camera_dirs = discover_camera_dirs(base_dir)
    n_cameras = len(camera_dirs)
    print(f"Found {n_cameras} camera(s): {[os.path.basename(d) for d in camera_dirs]}")
    
    # Open all camera video files
    video_paths = [os.path.join(cam_dir, video_filename) for cam_dir in camera_dirs]
    caps = []
    
    for i, path in enumerate(video_paths, 1):
        if not os.path.exists(path):
            raise RuntimeError(f"❌ Video file not found: {path}")
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            raise RuntimeError(f"❌ Failed to open video: {path}")
        caps.append(cap)
        
        # Print video info
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"  Camera{i}: {width}x{height}, {fps:.2f} FPS, {frame_count} frames")
    
    print(f"\nOutput directory: {output_dir}")
    print(f"Frame interval: {interval} (saving 1 out of every {interval} frames)")
    print(f"Rotation angles: {rotate_angles[:n_cameras]}")
    print(f"Output format: .{img_format} (quality: {quality})")
    print(f"Parallel jobs: {n_jobs} ({'multiprocessing' if use_multiprocessing else 'threading'})")
    print(f"Buffer size: {buffer_size} frames")
    print(f"Frame seeking: {'enabled' if use_seeking else 'disabled'} " + 
          ("(auto-enabled for interval > 5)" if use_seeking and not args.use_seeking else ""))
    print("\nProcessing...\n")
    
    frame_idx = 0
    written = 0
    start_time = time.time()
    seek_failures = 0
    
    # Get total frame count (minimum across all cameras)
    total_frames = min(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) for cap in caps)
    
    # Use ProcessPoolExecutor for CPU-bound tasks (merging/encoding)
    # or ThreadPoolExecutor if multiprocessing is disabled
    ExecutorClass = ProcessPoolExecutor if use_multiprocessing else ThreadPoolExecutor
    
    with ExecutorClass(max_workers=n_jobs) as executor:
        futures = []
        
        if use_seeking:
            # SEEKING MODE: Jump directly to frames we need
            while frame_idx < total_frames:
                frame_idx += interval
                
                if frame_idx >= total_frames:
                    break
                
                # Seek all cameras to target frame
                seek_success = True
                for cap in caps:
                    if not cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx):
                        seek_success = False
                        seek_failures += 1
                        break
                
                if not seek_success:
                    # If seeking fails, fall back to sequential reading
                    if seek_failures == 1:
                        print(f"⚠️  Warning: Frame seeking failed at frame {frame_idx}. Falling back to sequential reading.")
                    use_seeking = False
                    # Reset to beginning and switch to sequential mode
                    for cap in caps:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    frame_idx = 0
                    break
                
                # Read frames from all cameras
                results = [cap.read() for cap in caps]
                rets, frames = zip(*results)
                
                if not all(rets):
                    print("Reached end of one or more videos.")
                    break
                
                # Verify we're at the right frame (optional but recommended)
                actual_pos = int(caps[0].get(cv2.CAP_PROP_POS_FRAMES))
                if abs(actual_pos - frame_idx - 1) > 1:  # Allow 1 frame tolerance
                    if seek_failures < 5:
                        print(f"⚠️  Warning: Seek inaccuracy at frame {frame_idx} (got {actual_pos})")
                
                # Prepare output path
                out_path = os.path.join(output_dir, f"frame_{frame_idx:06d}.{img_format}")
                
                # Submit frame processing task
                frames_copy = [f.copy() for f in frames]
                future = executor.submit(
                    process_and_save_frame,
                    (frames_copy, rotate_angles[:n_cameras], out_path, img_format, quality)
                )
                futures.append(future)
                written += 1
                
                # Limit buffer size to avoid memory issues
                if len(futures) >= buffer_size:
                    oldest_future = futures.pop(0)
                    result = oldest_future.result()
                    if not result[1]:
                        print(f"⚠️  Warning: Failed to save {result[0]}")
                
                # Progress indicator
                if written % 50 == 0:
                    elapsed = time.time() - start_time
                    fps_processing = written / elapsed if elapsed > 0 else 0
                    print(f"✅ Queued {written} frames (#{frame_idx}) - {fps_processing:.1f} frames/sec")
        
        # SEQUENTIAL MODE: Read all frames, process every N-th
        if not use_seeking:
            while True:
                # Read frames from all cameras
                results = [cap.read() for cap in caps]
                rets, frames = zip(*results)
                
                if not all(rets):
                    print("Reached end of one or more videos.")
                    break
                
                frame_idx += 1
                
                # Only process every N-th frame
                if frame_idx % interval != 0:
                    continue
                
                # Prepare output path
                out_path = os.path.join(output_dir, f"frame_{frame_idx:06d}.{img_format}")
                
                # Submit frame processing task
                frames_copy = [f.copy() for f in frames]
                future = executor.submit(
                    process_and_save_frame,
                    (frames_copy, rotate_angles[:n_cameras], out_path, img_format, quality)
                )
                futures.append(future)
                written += 1
                
                # Limit buffer size to avoid memory issues
                if len(futures) >= buffer_size:
                    oldest_future = futures.pop(0)
                    result = oldest_future.result()
                    if not result[1]:
                        print(f"⚠️  Warning: Failed to save {result[0]}")
                
                # Progress indicator
                if written % 50 == 0:
                    elapsed = time.time() - start_time
                    fps_processing = written / elapsed if elapsed > 0 else 0
                    print(f"✅ Queued {written} frames (#{frame_idx}) - {fps_processing:.1f} frames/sec")
        
        # Wait for all remaining tasks to complete
        print(f"\nWaiting for {len(futures)} remaining tasks to complete...")
        for idx, future in enumerate(futures):
            result = future.result()
            if not result[1]:
                print(f"⚠️  Warning: Failed to save {result[0]}")
            if (idx + 1) % 10 == 0:
                print(f"  Completed {idx + 1}/{len(futures)}...")
    
    # Release video captures
    for cap in caps:
        cap.release()
    
    total_time = time.time() - start_time
    avg_fps = written / total_time if total_time > 0 else 0
    
    print(f"\n🎉 Done! Extracted {written} composite frames → {output_dir}")
    print(f"   Total video frames processed: {frame_idx}")
    print(f"   Frames saved (every {interval}): {written}")
    print(f"   Total time: {total_time:.2f} seconds")
    print(f"   Average speed: {avg_fps:.2f} frames/second")
    if seek_failures > 0:
        print(f"   Seek failures: {seek_failures} (used sequential fallback)")


if __name__ == "__main__":
    main()