from setuptools import setup, find_packages

setup(
	name='campy',
	version='2.0.1',
	packages=find_packages(),
	install_requires=[
					'imageio',
					'matplotlib',
					'numpy',
					'pyserial',
					'pyyaml',
					'scikit-image',
					'PyQt6>=6.4.0',
					],
	entry_points={
		"console_scripts": [
			"campy-acquire = campy.campy:Main",
			"campy-gui = campy.gui.app:main"
		]
	}
)