#!/usr/bin/env bash
# Builds Me on Wheels APK without Gradle: aapt2 -> javac -> d8 -> zipalign -> apksigner.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-$ROOT/sdk}"
BT=$SDK/build-tools/34.0.0
JAR=$SDK/platforms/android-34/android.jar
OUT=$ROOT/out
A=$ROOT/android

if [ ! -x "$BT/aapt2" ] || [ ! -f "$JAR" ]; then
  mkdir -p $SDK/cmdline-tools
  if [ ! -x $SDK/cmdline-tools/latest/bin/sdkmanager ]; then
    curl -sSfL -o /tmp/clt.zip https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
    unzip -q -o /tmp/clt.zip -d $SDK/cmdline-tools && mv $SDK/cmdline-tools/cmdline-tools $SDK/cmdline-tools/latest
  fi
  yes | $SDK/cmdline-tools/latest/bin/sdkmanager --sdk_root=$SDK --licenses >/dev/null || true
  $SDK/cmdline-tools/latest/bin/sdkmanager --sdk_root=$SDK "build-tools;34.0.0" "platforms;android-34" >/dev/null
fi

rm -rf $OUT && mkdir -p $OUT/res $OUT/classes $OUT/dex
$BT/aapt2 compile --dir $A/res -o $OUT/res/compiled.zip
$BT/aapt2 link -o $OUT/base.apk -I $JAR --manifest $A/AndroidManifest.xml \
  -A $ROOT/assets $OUT/res/compiled.zip --java $OUT/gen --auto-add-overlay \
  --min-sdk-version 24 --target-sdk-version 34 --version-code $((${GITHUB_RUN_NUMBER:-1}+100)) --version-name "2.${GITHUB_RUN_NUMBER:-0}" --replace-version
echo "Java sources:"; find $A/src $OUT/gen -name '*.java'
javac --release 8 -nowarn -Xlint:-options -encoding UTF-8 -classpath $JAR \
  -d $OUT/classes $(find $A/src $OUT/gen -name '*.java') || javac -source 8 -target 8 -Xlint:-options -encoding UTF-8 -bootclasspath $JAR -classpath $JAR -d $OUT/classes $(find $A/src $OUT/gen -name '*.java')
echo "Classes:"; find $OUT/classes -name '*.class'
test -f $OUT/classes/com/meonwheels/app/MainActivity.class
$BT/d8 --release --min-api 24 --lib $JAR --output $OUT/dex $(find $OUT/classes -name '*.class')
cp $OUT/base.apk $OUT/unsigned.apk
ls -la $OUT/dex
(cd $OUT/dex && zip -j ../unsigned.apk classes.dex)
unzip -l $OUT/unsigned.apk | grep -E "classes.dex|AndroidManifest" 
$BT/zipalign -f -p 4 $OUT/unsigned.apk $OUT/aligned.apk

KS=$ROOT/release.keystore
if [ ! -f $KS ]; then
  keytool -genkeypair -keystore $KS -storepass meonwheels -keypass meonwheels -alias mow \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Me on Wheels, O=Me on Wheels, C=PK" >/dev/null 2>&1
fi
$BT/apksigner sign --ks $KS --ks-pass pass:meonwheels --key-pass pass:meonwheels --ks-key-alias mow \
  --out "$OUT/Me on Wheels.apk" $OUT/aligned.apk
$BT/apksigner verify "$OUT/Me on Wheels.apk" && ls -la "$OUT/Me on Wheels.apk"
