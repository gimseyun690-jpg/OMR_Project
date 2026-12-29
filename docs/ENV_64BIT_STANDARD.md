# Windows 개발 환경

기본 실행 환경은 Python 3.10 64비트입니다. [프로젝트 안내](../README.md)에서 저장소 안의 `.venv`를 만드는 방법과 스캐너 없이 검토 화면을 여는 방법을 확인할 수 있습니다.

## 실행 환경 점검

저장소 루트에서 PowerShell을 사용합니다. 하나의 가상환경에 패키지를 설치하고 같은 경로의 Python으로 앱을 실행합니다.

```powershell
.\.venv\Scripts\python.exe -c "import sys, struct; print(sys.executable, struct.calcsize('P')*8)"
.\.venv\Scripts\python.exe -c "import PySide2, qfluentwidgets, cv2, numpy; print(cv2.__version__, numpy.__version__)"
.\.venv\Scripts\python.exe -m pip check
```

- 첫 명령에서 실행 파일 경로와 `64`를 확인합니다. 편집기에서도 같은 인터프리터를 선택합니다.
- `qfluentwidgets`는 [requirements.txt](../requirements.txt)의 `PySide2-Fluent-Widgets`가 제공하는 모듈입니다.
- Qt 플러그인이나 NumPy 호환성 오류가 발생하면 새 가상환경에서 지정된 버전으로 설치합니다. 기본 조합은 PySide2 5.15.2.1, NumPy 1.26.4, OpenCV 4.10.0.84입니다.

## D 드라이브에 별도 가상환경을 두는 경우

[setup_venv64_d.ps1](../tools/setup_venv64_d.ps1)과 [check_venv64_d.ps1](../tools/check_venv64_d.ps1)은 기본적으로 `D:\OMR_Project_envs\.venv64`를 사용합니다. [run_main_64.bat](../run_main_64.bat)과 저장소의 VS Code 작업 영역도 이 경로에 맞춰져 있습니다. 위의 `.venv`를 사용하면 이 도구들은 필요하지 않습니다.

## 설치 파일 만들기

Windows 64비트에서 Python 3.10, Python Launcher, Inno Setup 6를 준비합니다.

```powershell
.\packaging\build_installer.ps1
```

[빌드 스크립트](../packaging/build_installer.ps1)는 `.venv-build`에 [빌드용 패키지](../requirements-build.txt)를 설치한 후 PyInstaller와 Inno Setup을 차례로 실행합니다. 결과물의 기본 경로는 `release\OMR_Project_Setup_v1.0.0.exe`입니다. 배포용 번들에는 앱 리소스를 포함하며 로컬 스캔 파일과 작업 DB는 제외합니다.
