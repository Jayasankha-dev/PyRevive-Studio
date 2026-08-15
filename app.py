import os
import sys
import webview
import struct
import zlib
import subprocess
import marshal
import dis
import io
from uuid import uuid4 as uniquename

# --- PyInstExtractor Core Logic ---
class CTOCEntry:
    def __init__(self, position, cmprsdDataSize, uncmprsdDataSize, cmprsFlag, typeCmprsData, name):
        self.position = position
        self.cmprsdDataSize = cmprsdDataSize
        self.uncmprsdDataSize = uncmprsdDataSize
        self.cmprsFlag = cmprsFlag
        self.typeCmprsData = typeCmprsData
        self.name = name

class PyInstArchive:
    PYINST20_COOKIE_SIZE = 24
    PYINST21_COOKIE_SIZE = 24 + 64
    MAGIC = b'MEI\014\013\012\013\016'

    def __init__(self, path):
        self.filePath = path
        self.pycMagic = b'\0' * 4
        self.barePycList = []

    def open(self):
        try:
            self.fPtr = open(self.filePath, 'rb')
            self.fileSize = os.stat(self.filePath).st_size
        except:
            return False
        return True

    def close(self):
        try: 
            self.fPtr.close()
        except: 
            pass

    def checkFile(self):
        searchChunkSize = 8192
        endPos = self.fileSize
        self.cookiePos = -1
        while True:
            startPos = endPos - searchChunkSize if endPos >= searchChunkSize else 0
            chunkSize = endPos - startPos
            if chunkSize < len(self.MAGIC): 
                break
            self.fPtr.seek(startPos, os.SEEK_SET)
            data = self.fPtr.read(chunkSize)
            offs = data.rfind(self.MAGIC)
            if offs != -1:
                self.cookiePos = startPos + offs
                break
            endPos = startPos + len(self.MAGIC) - 1
            if startPos == 0: 
                break
        if self.cookiePos == -1: 
            return False
        self.fPtr.seek(self.cookiePos + self.PYINST20_COOKIE_SIZE, os.SEEK_SET)
        self.pyinstVer = 21 if b'python' in self.fPtr.read(64).lower() else 20
        return True

    def getCArchiveInfo(self):
        try:
            self.fPtr.seek(self.cookiePos, os.SEEK_SET)
            if self.pyinstVer == 20:
                (_, lengthofPackage, toc, tocLen, pyver) = struct.unpack('!8siiii', self.fPtr.read(self.PYINST20_COOKIE_SIZE))
            else:
                (_, lengthofPackage, toc, tocLen, pyver, _) = struct.unpack('!8sIIii64s', self.fPtr.read(self.PYINST21_COOKIE_SIZE))
        except: 
            return False
        self.pymaj, self.pymin = (pyver//100, pyver%100) if pyver >= 100 else (pyver//10, pyver%10)
        tailBytes = self.fileSize - self.cookiePos - (self.PYINST20_COOKIE_SIZE if self.pyinstVer == 20 else self.PYINST21_COOKIE_SIZE)
        self.overlaySize = lengthofPackage + tailBytes
        self.overlayPos = self.fileSize - self.overlaySize
        self.tableOfContentsPos = self.overlayPos + toc
        self.tableOfContentsSize = tocLen
        return True

    def parseTOC(self):
        self.fPtr.seek(self.tableOfContentsPos, os.SEEK_SET)
        self.tocList = []
        parsedLen = 0
        while parsedLen < self.tableOfContentsSize:
            (entrySize,) = struct.unpack('!i', self.fPtr.read(4))
            nameLen = struct.calcsize('!iIIIBc')
            (entryPos, cmprsdDataSize, uncmprsdDataSize, cmprsFlag, typeCmprsData, name) = struct.unpack('!IIIBc{0}s'.format(entrySize - nameLen), self.fPtr.read(entrySize - 4))
            try: 
                name = name.decode("utf-8").rstrip("\0")
            except: 
                name = str(uniquename())
            if name.startswith("/"): 
                name = name.lstrip("/")
            if len(name) == 0: 
                name = str(uniquename())
            self.tocList.append(CTOCEntry(self.overlayPos + entryPos, cmprsdDataSize, uncmprsdDataSize, cmprsFlag, typeCmprsData, name))
            parsedLen += entrySize

    def _writeRawData(self, filepath, data):
        nm = filepath.replace('\\', os.path.sep).replace('/', os.path.sep)
        nmDir = os.path.dirname(nm)
        if nmDir != '' and not os.path.exists(nmDir): 
            os.makedirs(nmDir)
        with open(nm, 'wb') as f: 
            f.write(data)

    def _ensureUnique(self, fileName, ext=""):
        if os.path.exists(fileName + ext): 
            return fileName + "_" + str(uniquename())
        return fileName

    def extractFiles(self):
        extractionDir = os.path.join(os.getcwd(), os.path.basename(self.filePath) + '_extracted')
        if not os.path.exists(extractionDir): 
            os.mkdir(extractionDir)
        os.chdir(extractionDir)
        for entry in self.tocList:
            self.fPtr.seek(entry.position, os.SEEK_SET)
            data = self.fPtr.read(entry.cmprsdDataSize)
            if entry.cmprsFlag == 1:
                try: 
                    data = zlib.decompress(data)
                except: 
                    continue
            if entry.typeCmprsData in [b'd', b'o']: 
                continue
            basePath = os.path.dirname(entry.name)
            if basePath != '' and not os.path.exists(basePath): 
                os.makedirs(basePath)
            if entry.typeCmprsData == b's':
                entry.name = self._ensureUnique(entry.name, '.pyc')
                if self.pycMagic == b'\0'*4: 
                    self.barePycList.append(entry.name + '.pyc')
                self._writePyc(entry.name + '.pyc', data)
            elif entry.typeCmprsData in [b'M', b'm']:
                entry.name = self._ensureUnique(entry.name, '.pyc')
                if data[2:4] == b'\r\n':
                    if self.pycMagic == b'\0'*4: 
                        self.pycMagic = data[0:4]
                    self._writeRawData(entry.name + '.pyc', data)
                else:
                    if self.pycMagic == b'\0'*4: 
                        self.barePycList.append(entry.name + '.pyc')
                    self._writePyc(entry.name + '.pyc', data)
            else:
                entry.name = self._ensureUnique(entry.name)
                self._writeRawData(entry.name, data)
        for pycFile in self.barePycList:
            if os.path.exists(pycFile):
                with open(pycFile, 'r+b') as pf: 
                    pf.write(self.pycMagic)

    def _writePyc(self, filename, data):
        with open(filename, 'wb') as pycFile:
            pycFile.write(self.pycMagic)
            pycFile.write(b'\0' * 12)
            pycFile.write(data)

# --- WebView API Controller ---
class Api:
    def select_and_extract(self):
        window = webview.active_window()
        file_types = ('Executable Files (*.exe)', 'All files (*.*)')
        result = window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types)
        
        if not result:
            return "Status: No file selected."
        
        exe_path = result[0]
        try:
            arch = PyInstArchive(exe_path)
            if arch.open() and arch.checkFile() and arch.getCArchiveInfo():
                arch.parseTOC()
                arch.extractFiles()
                arch.close()
                extracted_dir = exe_path + "_extracted"
                return f"Success! Extracted to:\n{extracted_dir}"
            else:
                arch.close()
                return "Error: Invalid PyInstaller file."
        except Exception as e:
            return f"Error: {str(e)}"

    def select_and_convert_pyc(self):
        window = webview.active_window()
        file_types = ('Python Compiled Files (*.pyc)', 'All files (*.*)')
        result = window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types)
        
        if not result:
            return "Status: No .pyc file selected."
        
        pyc_path = result[0]
        output_dir = os.path.dirname(pyc_path)
        
        try:
            cmd = f'pylingual "{pyc_path}" -o "{output_dir}"'
            process = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if process.returncode == 0:
                return f"Success! Decompiled with PyLingual.\nSaved in: {output_dir}"
            else:
                with open(pyc_path, 'rb') as f:
                    pyc_data = f.read()
                
                fallback_output = os.path.join(output_dir, "recovered_bytecode.py")
                code_obj = None
                for offset in [16, 12, 8, 0]:
                    try:
                        code_obj = marshal.loads(pyc_data[offset:])
                        break
                    except:
                        continue
                
                if code_obj:
                    buffer = io.StringIO()
                    old_stdout = sys.stdout
                    sys.stdout = buffer
                    dis.dis(code_obj)
                    sys.stdout = old_stdout
                    disassembled_code = buffer.getvalue()
                else:
                    disassembled_code = "# Python bytecode structure format. Please drop this .pyc file directly into pilingual.io for instant clean recovery."

                with open(fallback_output, 'w', encoding='utf-8') as out_f:
                    out_f.write(disassembled_code)

                return f"Notice: PyLingual CLI incompatible environment.\nSafely generated bytecode backup at:\n{fallback_output}\n(Tip: Upload .pyc to pilingual.io for 100% clean source)"
        except Exception as e:
            return f"Error: {str(e)}"

# --- Resource Path Helper for PyInstaller Bundle ---
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

if __name__ == '__main__':
    api = Api()
    html_path = resource_path('index.html')
    webview.create_window('PyRevive Studio', html_path, js_api=api, width=600, height=520)
    webview.start()