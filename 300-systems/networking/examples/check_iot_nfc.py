"""Compile owned NFC lesson sources;run only pure-Java APDU dispatch checks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def run(android_jar=None):
    source = Path(__file__).parent / 'iot-nfc-demo'
    receipt = {'javac': subprocess.run(['javac', '-version'], capture_output=True, text=True, check=True).stdout.strip()}
    with tempfile.TemporaryDirectory(prefix='tech-nfc-java-') as output:
        subprocess.run(['javac', '-d', output, str(source/'DemoApdu.java'),
                        str(source/'DemoApduCheck.java')], check=True, capture_output=True, text=True)
        result = subprocess.run(['java', '-cp', output, 'example.iot.DemoApduCheck'],
                                check=True, capture_output=True, text=True)
        receipt['pure_java'] = json.loads(result.stdout)
        if android_jar is not None:
            jar = Path(android_jar).resolve(strict=True)
            result = subprocess.run(['javac', '-Xlint:deprecation', '-cp', str(jar), '-d', output,
                                     *[str(source/f) for f in ['DemoApdu.java', 'NdefReaderActivity.java', 'DemoHceService.java']]],
                                    capture_output=True, text=True)
            result.check_returncode()
            receipt['android_typecheck'] = {'sdk_jar': str(jar), 'sha256': hashlib.sha256(jar.read_bytes()).hexdigest(),
                                             'exit': result.returncode, 'diagnostics': result.stderr,
                                             'scope': 'Java API compilation only;no APK/resource package build,install,Android runtime,NFC RF or payment execution.'}
        else:
            receipt['android_typecheck'] = {'status': 'not requested;pass an explicit installed Android platform jar'}
        for name in ['AndroidManifest.xml', 'res/xml/apduservice.xml', 'res/values/strings.xml']:
            ET.parse(source/name)
        receipt['xml'] = 'Three XML files parse;declared string/resource files present. Not Android resource packaging.'
    receipt['cleanup'] = 'Owned Java class output directory removed;SDK read only;no emulator,app,radio or existing device touched.'
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--android-jar', help='explicit installed platform android.jar for optional API compilation')
    args = parser.parse_args()
    print(json.dumps(run(args.android_jar), indent=2))
