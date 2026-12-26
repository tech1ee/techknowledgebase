"""Run pure GATT control checks;optionally API-compile Android examples offline."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def run(android_jar=None):
    source = Path(__file__).parent / 'bluetooth-gatt-demo'
    receipt = {'javac': subprocess.run(['javac','-version'],capture_output=True,text=True,check=True).stdout.strip()}
    with tempfile.TemporaryDirectory(prefix='tech-bluetooth-java-') as output:
        subprocess.run(['javac','-d',output,*[str(source/f) for f in ['SubscriptionFlow.java','SubscriptionFlowCheck.java']]],capture_output=True,text=True,check=True)
        result = subprocess.run(['java','-cp',output,'example.bluetooth.SubscriptionFlowCheck'],capture_output=True,text=True,check=True)
        receipt['JVM'] = json.loads(result.stdout)
        if android_jar:
            jar = Path(android_jar).resolve(strict=True)
            result = subprocess.run(['javac','-Xlint:deprecation','-cp',str(jar),'-d',output,
                                     *[str(source/f) for f in ['SubscriptionFlow.java','AndroidGattSubscription.java','BoundedHeartScan.java','RfcommLineClient.java']]],capture_output=True,text=True)
            result.check_returncode()
            receipt['Android_API'] = {'jar':str(jar),'sha256':hashlib.sha256(jar.read_bytes()).hexdigest(),'exit':result.returncode,
                                      'diagnostics':result.stderr,'scope':'Actual Java API37 compilation;no Android runtime,manifest/APK build,radio scan/GATT/RFCOMM/profile/pairing or physical device operation.'}
        else: receipt['Android_API'] = {'status':'not requested;pass an explicit installed API37 android.jar'}
    receipt['cleanup'] = 'Owned Java class-output directory removed;SDK read-only;no radio,device,app,adapter/global settings or existing resource touched.'
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--android-jar')
    args = parser.parse_args()
    print(json.dumps(run(args.android_jar),indent=2))
