# REVision for Windows

The Windows x64 preview uses one local application folder and a separate model library for each Windows user. The main download includes the catalog, dimensions, STEP hardware and viewer. Install a vehicle only when you want its full geometry.

## First use

1. Extract the Windows ZIP. Keep the executable, DLLs and notices together. Run **REVision.exe** from the extracted folder. This preview is unsigned. Download it only from the [project releases](https://github.com/Officialsparxx/REVision/releases) and compare its SHA-256 with the value on the release page.
2. In **Garage**, open **Model library → Downloads** or choose **Buick → Riviera → 1997** in the vehicle menus. Select **Download full sized version**. Both trims share one package. When **Installed on this PC** appears, choose **Open car** for either trim. A successful install also adds the Engine workspace.
3. Close and reopen the app. It checks the installed file locally. You can now use the model offline. A separate account or Git installation is unnecessary.

For a manual transfer, save the stock ZIP from the [model library](library.md) beside **REVision.exe** and leave it zipped. Use the same button. A matching local copy takes priority over the network. After installation you can remove the transfer copy.

The app uses Windows x64, .NET Framework 4.8 and the [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). The interactive 3D view requires WebGL 2 and enough graphics memory for the selected geometry. The L67 view has about 20.1 million triangles. The model is a reconstruction with estimated dimensions and unresolved fit questions.

## Storage and recovery

Models live under **%LOCALAPPDATA%\REVision\Models** in folders named by the ZIP's SHA-256. The separate **WebView** folder holds the browser profile. Moving the app or installing another copy of the same build preserves the model library. Clearing browser data does not remove the ZIP. A different Windows account has its own storage.

The app verifies the expected byte count, SHA-256 and ZIP member list before activating a download. Temporary files use the .partial suffix. Replacement revisions get separate folders. If the download stops, check your connection and disk space, then try again. If a damaged transfer copy sits beside the executable, replace it with the matching file or move it away so the app can use GitHub. The app never silently substitutes a lower-quality model.

To reclaim storage, close REVision and remove only the model ZIP you no longer need from its hash folder. Leftover partial downloads can be removed with the app closed. Keep your own saved parts, evidence and layouts separate.

## Building from source

Prepare Node dependencies and the hardware folder as in the [Core build](https://github.com/Officialsparxx/REVision#build-core-locally). Use Python 3.12. On Windows with .NET Framework 4.8, run the following from the repository root in PowerShell, using a new output folder.

~~~powershell
Invoke-WebRequest -Uri https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.4370.26/microsoft.web.webview2.1.0.4370.26.nupkg -OutFile build/WebView2.nupkg
python tools/build_desktop.py build build/desktop --sdk build/WebView2.nupkg
~~~

The builder checks the pinned [NuGet package](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.4370.26) and only extracts the named WebView2 libraries, loader and notices. It compiles with the Windows .NET Framework compiler. Only the Core application and the model pin are embedded. The executable never starts a local HTTP server. The WebView receives a bundled document under a virtual HTTPS origin and can request only the installation, status and four named data inputs. The native host owns the fixed release URL and file paths. External references open in the default browser.

For a non-rendering installation test, download the stock ZIP and run the command below. It uses a temporary model library and leaves your installed files untouched. Add **--live** to repeat the download against the pinned GitHub asset. That option transfers another copy of the ZIP.

~~~powershell
python tests/desktop.py path/to/Riviera-1997-Full.zip
~~~

To test the visible controls in a **trusted build**, use the commands below. The check runs the Windows application code from the ZIP in a temporary profile with GPU and WebGL disabled. It clicks the Garage button, switches trims, checks the Engine workspace and reloads the app. The first command uses local bytes. The second downloads the model from GitHub. Rendering requires a separate graphics check.

~~~powershell
python tests/desktop_window.py build/desktop/REVision-Windows-x64.zip --stock path/to/Riviera-1997-Full.zip
python tests/desktop_window.py build/desktop/REVision-Windows-x64.zip --live
~~~

When preparing a new model revision, review the geometry, evidence and rights first. Keep the [release catalog](model-downloads.md) and desktop pin in agreement. A future desktop build needs an explicit integration for any additional model family. A published ZIP alone cannot establish compatibility.
