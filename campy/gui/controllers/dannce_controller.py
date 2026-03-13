"""
DANNCE Inference Controller
Manages QProcess lifecycle for DANNCE pipeline steps:
  - com-predict <com_config.yaml>   (Center of Mass prediction)
  - dannce-predict <dannce_config.yaml>  (3D pose prediction)

Each step can be run independently or sequentially (both).
Uses `conda run` to execute commands in a separate conda environment,
since DANNCE requires Python 3.7 while this project uses PyQt6 (Python 3.8+).
"""

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, pyqtSignal
import os
import re
import logging
import glob as globmod


class DannceController(QObject):
    """Controller for managing DANNCE inference via QProcess"""

    # Signals
    inference_started = pyqtSignal()
    inference_progress = pyqtSignal(int, int, str)  # current_step, total_steps, message
    inference_completed = pyqtSignal(dict)  # results dict with output paths
    inference_cancelled = pyqtSignal()
    inference_error = pyqtSignal(str)  # error message

    def __init__(self, parent=None):
        super().__init__(parent)

        self._process = None
        self._current_step = "idle"  # "idle", "com_predict", "dannce_predict"
        self._mode = "both"  # "com_only", "dannce_only", "both"
        self._settings = {}
        self._stderr_lines = []
        self._stdout_buffer = ""
        self.is_running = False

        # Progress regex: matches patterns like "100/3600"
        self._progress_re = re.compile(r'(\d+)/(\d+)')

    def start_com_predict(self, settings: dict) -> bool:
        """Run only COM predict step."""
        return self._start_pipeline(settings, mode="com_only")

    def start_dannce_predict(self, settings: dict) -> bool:
        """Run only DANNCE predict step."""
        return self._start_pipeline(settings, mode="dannce_only")

    def start_both(self, settings: dict) -> bool:
        """Run COM predict followed by DANNCE predict."""
        return self._start_pipeline(settings, mode="both")

    def _start_pipeline(self, settings: dict, mode: str) -> bool:
        """
        Start DANNCE inference pipeline via QProcess.

        Args:
            settings: dict from DanncePanel.get_settings()
            mode: "com_only", "dannce_only", or "both"
        """
        if self.is_running:
            self.inference_error.emit("Inference is already running")
            return False

        # Validate settings for the requested mode
        error = self._validate_settings(settings, mode)
        if error:
            self.inference_error.emit(error)
            return False

        self._settings = settings
        self._mode = mode
        self._stderr_lines = []
        self.is_running = True

        self.inference_started.emit()

        if mode == "dannce_only":
            self._start_step("dannce_predict")
        else:
            self._start_step("com_predict")

        return True

    def cancel_inference(self):
        """Cancel running inference"""
        if not self.is_running or not self._process:
            return

        logging.info("Cancelling DANNCE inference...")

        try:
            self._process.kill()
        except Exception as e:
            logging.error(f"Error cancelling inference: {e}")

        self.is_running = False
        self._current_step = "idle"
        self.inference_cancelled.emit()

    def _start_step(self, step_name: str):
        """Start a pipeline step as a QProcess"""
        self._current_step = step_name
        self._stdout_buffer = ""

        settings = self._settings
        conda_env = settings.get('conda_env', 'dannce')
        workdir = settings['workdir']

        # Build the DANNCE CLI command
        if step_name == "com_predict":
            com_config = settings['com_config']
            if not os.path.isabs(com_config):
                com_config = os.path.join(workdir, com_config)
            cli_args = ["com-predict", os.path.abspath(com_config)]
        else:
            dannce_config = settings['dannce_config']
            if not os.path.isabs(dannce_config):
                dannce_config = os.path.join(workdir, dannce_config)
            cli_args = ["dannce-predict", os.path.abspath(dannce_config)]

        if settings.get('max_num_samples', 0) > 0:
            cli_args.extend(["--max-num-samples", str(settings['max_num_samples'])])

        # Build conda run command
        program = "conda"
        args = ["run", "-n", conda_env, "--no-banner"] + cli_args

        logging.info(f"Starting {step_name}: conda {' '.join(args)}")

        # Create QProcess
        self._process = QProcess(self)
        self._process.setWorkingDirectory(workdir)

        # Set CUDA_VISIBLE_DEVICES
        env = QProcessEnvironment.systemEnvironment()
        if settings.get('gpu_ids'):
            env.insert("CUDA_VISIBLE_DEVICES", settings['gpu_ids'])
        self._process.setProcessEnvironment(env)

        # Connect signals
        self._process.readyReadStandardOutput.connect(self._on_stdout_ready)
        self._process.readyReadStandardError.connect(self._on_stderr_ready)
        self._process.finished.connect(self._on_step_finished)
        self._process.errorOccurred.connect(self._on_process_error)

        step_label = "COM Predict" if step_name == "com_predict" else "DANNCE Predict"
        offset = self._progress_offset()
        self.inference_progress.emit(offset, 100, f"Starting {step_label}...")

        self._process.start(program, args)

    def _progress_offset(self) -> int:
        """Get progress offset based on current step and mode"""
        if self._mode == "com_only":
            return 0  # 0-100 for COM
        elif self._mode == "dannce_only":
            return 0  # 0-100 for DANNCE
        else:  # both
            return 0 if self._current_step == "com_predict" else 50

    def _progress_scale(self) -> int:
        """Get progress scale (range) for current step"""
        if self._mode == "both":
            return 50  # each step gets 0-50 range
        else:
            return 100  # single step gets full 0-100 range

    def _on_stdout_ready(self):
        """Handle stdout data from QProcess"""
        data = self._process.readAllStandardOutput()
        text = bytes(data).decode('utf-8', errors='replace')
        self._stdout_buffer += text

        # Process complete lines
        while '\n' in self._stdout_buffer:
            line, self._stdout_buffer = self._stdout_buffer.split('\n', 1)
            line = line.strip()
            if not line:
                continue

            logging.debug(f"DANNCE stdout: {line}")

            # Parse progress patterns like "100/3600"
            match = self._progress_re.search(line)
            if match:
                current_sample = int(match.group(1))
                total_samples = int(match.group(2))
                if total_samples > 0:
                    offset = self._progress_offset()
                    scale = self._progress_scale()
                    scaled = offset + int((current_sample / total_samples) * scale)
                    step_label = "COM" if self._current_step == "com_predict" else "DANNCE"
                    self.inference_progress.emit(
                        scaled, 100,
                        f"{step_label}: {current_sample}/{total_samples}"
                    )

    def _on_stderr_ready(self):
        """Handle stderr data from QProcess"""
        data = self._process.readAllStandardError()
        text = bytes(data).decode('utf-8', errors='replace')
        for line in text.splitlines():
            line = line.strip()
            if line:
                self._stderr_lines.append(line)
                logging.debug(f"DANNCE stderr: {line}")

    def _on_step_finished(self, exit_code: int, exit_status):
        """Handle QProcess step completion"""
        if exit_code != 0:
            self.is_running = False
            stderr_text = '\n'.join(self._stderr_lines[-30:])
            step_label = "COM Predict" if self._current_step == "com_predict" else "DANNCE Predict"
            error_msg = f"{step_label} failed (exit code {exit_code})"
            if stderr_text:
                error_msg += f":\n{stderr_text}"
            logging.error(error_msg)
            self._current_step = "idle"
            self.inference_error.emit(error_msg)
            return

        if self._current_step == "com_predict" and self._mode == "both":
            # Transition to DANNCE predict
            self.inference_progress.emit(50, 100, "COM Predict completed, starting DANNCE Predict...")
            self._start_step("dannce_predict")
        else:
            # Pipeline complete (single step or both finished)
            self.inference_progress.emit(95, 100, "Collecting results...")
            results = self._collect_results()
            self.is_running = False
            self._current_step = "idle"
            self.inference_progress.emit(100, 100, "Complete")
            self.inference_completed.emit(results)

    def _on_process_error(self, error):
        """Handle QProcess error (e.g., failed to start)"""
        if not self.is_running:
            return

        error_map = {
            QProcess.ProcessError.FailedToStart: "Failed to start conda. Is conda installed and in PATH?",
            QProcess.ProcessError.Crashed: "DANNCE process crashed",
            QProcess.ProcessError.Timedout: "DANNCE process timed out",
            QProcess.ProcessError.WriteError: "Write error communicating with DANNCE process",
            QProcess.ProcessError.ReadError: "Read error communicating with DANNCE process",
            QProcess.ProcessError.UnknownError: "Unknown error in DANNCE process",
        }
        error_msg = error_map.get(error, f"QProcess error: {error}")
        logging.error(error_msg)

        self.is_running = False
        self._current_step = "idle"
        self.inference_error.emit(error_msg)

    def _collect_results(self) -> dict:
        """Collect results by reading io.yaml and scanning output directories"""
        settings = self._settings
        workdir = settings['workdir']
        results = {
            'success': True,
            'workdir': workdir,
            'video_folder': settings.get('video_folder', ''),
            'mode': self._mode,
        }

        # Parse io.yaml to find output directories
        io_yaml_path = os.path.join(workdir, 'io.yaml')
        com_predict_dir = os.path.join(workdir, 'COM', 'predict_results')
        dannce_predict_dir = os.path.join(workdir, 'DANNCE', 'predict_results')

        try:
            import yaml
            with open(io_yaml_path, 'r') as f:
                io_config = yaml.safe_load(f)

            com_predict_dir = os.path.join(
                workdir, io_config.get('com_predict_dir', './COM/predict_results/')
            )
            dannce_predict_dir = os.path.join(
                workdir, io_config.get('dannce_predict_dir', './DANNCE/predict_results/')
            )
        except ImportError:
            logging.warning("yaml not available, using default output directories")
        except Exception as e:
            logging.warning(f"Failed to parse io.yaml: {e}, using default directories")

        results['com_predict_dir'] = com_predict_dir
        results['dannce_predict_dir'] = dannce_predict_dir

        # Find DANNCE output files
        if os.path.isdir(dannce_predict_dir):
            mat_files = globmod.glob(os.path.join(dannce_predict_dir, "save_data_*.mat"))
            if mat_files:
                results['dannce_output'] = sorted(mat_files)[-1]

        # Find COM output files
        if os.path.isdir(com_predict_dir):
            com_files = globmod.glob(os.path.join(com_predict_dir, "com3d*.mat"))
            if com_files:
                results['com_output'] = sorted(com_files)[-1]

        logging.info(f"DANNCE inference completed. Results: {results}")
        return results

    def _validate_settings(self, settings: dict, mode: str) -> str:
        """Validate inference settings. Returns error message or empty string."""
        workdir = settings.get('workdir', '')
        if not workdir:
            return "Working directory is required"
        if not os.path.isdir(workdir):
            return f"Working directory not found: {workdir}"

        # Check io.yaml exists in workdir
        io_yaml = os.path.join(workdir, 'io.yaml')
        if not os.path.isfile(io_yaml):
            return f"io.yaml not found in working directory: {workdir}"

        # Validate COM config if needed
        if mode in ("com_only", "both"):
            com_config = settings.get('com_config', '')
            if not com_config:
                return "COM config file is required"
            com_abs = com_config if os.path.isabs(com_config) else os.path.join(workdir, com_config)
            if not os.path.isfile(com_abs):
                return f"COM config not found: {com_config}"

        # Validate DANNCE config if needed
        if mode in ("dannce_only", "both"):
            dannce_config = settings.get('dannce_config', '')
            if not dannce_config:
                return "DANNCE config file is required"
            dannce_abs = dannce_config if os.path.isabs(dannce_config) else os.path.join(workdir, dannce_config)
            if not os.path.isfile(dannce_abs):
                return f"DANNCE config not found: {dannce_config}"

        if not settings.get('video_folder'):
            return "Video folder is required"

        conda_env = settings.get('conda_env', 'dannce')
        if not conda_env:
            return "Conda environment name is required"

        return ""
