from setuptools import setup
import os
from glob import glob

package_name = 'my_g1_audio'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name, ['my_g1_audio/silero_vad.onnx']),
    ],
    install_requires=[
        'setuptools',
        'numpy',
        'requests',
        'langdetect',
    ],
    extras_require={
        'ear': [
            'onnxruntime',
            'faster-whisper',
            'opencc-python-reimplemented',
        ],
    },
    zip_safe=True,
    maintainer='luolixin',
    maintainer_email='luolixin@todo.todo',
    description='G1 voice bridge and task-planning brain nodes',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'brain_update_service = my_g1_audio.brain_update:main',
            'ear_service = my_g1_audio.audio_bridge_node:main',
        ],
    },
)
