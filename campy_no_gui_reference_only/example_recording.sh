# Example script demonstrating automated campy recording
#
# Usage: ./example_recording.sh
#
# Customize the parameters below for your specific setup

# Activate conda environment
echo "Activating campy environment..."
source /opt/anaconda3/etc/profile.d/conda.sh

conda activate campy

# Check if activation was successful
if [ "$CONDA_DEFAULT_ENV" != "campy" ]; then
    echo "ERROR: Failed to activate campy environment"
    exit 1
fi

echo "Environment activated: $CONDA_DEFAULT_ENV"

# Configuration parameters
PFS_FILE="configs/100FPS_3.5kExpo_cropped.pfs"
CONFIG_FILE="configs/4cams.yaml"
OUTPUT_FOLDER="/home/user/Videos/$(date +%Y%m%d_%H%M%S)_recording"
FRAME_RATE=100
DURATION=30
ARDUINO_PORT="/dev/ttyACM0"
ARDUINO_PIN=2

echo ""
echo "Recording parameters:"
echo "  PFS File: $PFS_FILE"
echo "  Config: $CONFIG_FILE"
echo "  Output: $OUTPUT_FOLDER"
echo "  Frame Rate: $FRAME_RATE Hz"
echo "  Duration: $DURATION seconds"
echo "  Arduino: $ARDUINO_PORT (pin $ARDUINO_PIN)"
echo ""

# Create output directory if it doesn't exist
mkdir -p "$OUTPUT_FOLDER"

# Run the automated recording script
python run_campy_recording.py \
  --pfs "$PFS_FILE" \
  --config "$CONFIG_FILE" \
  --output "$OUTPUT_FOLDER" \
  --framerate $FRAME_RATE \
  --duration $DURATION \
  --arduino-port "$ARDUINO_PORT" \
  --arduino-pin $ARDUINO_PIN

# Check exit status
if [ $? -eq 0 ]; then
    echo ""
    echo "Recording completed successfully!"
    echo "Videos saved to: $OUTPUT_FOLDER"
else
    echo ""
    echo "Recording failed! Check log file for details."
    exit 1
fi

