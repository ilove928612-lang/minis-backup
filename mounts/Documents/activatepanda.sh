#!/system/bin/sh
SDK=$(echo $(getprop ro.build.version.sdk))
echo $SDK
O=26

if [ $SDK -lt $O ]; then
    PS_ARGS=""
else
    PS_ARGS="-A"
fi

set a=`ps $PS_ARGS | grep com.android.adnap:daemon`;
if [ $2 ]; then
    echo '1'
    kill $2
    kill -9 $2
fi

set a=`ps $PS_ARGS | grep com.panda.gamepad:i`;
if [ $2 ]; then
    echo '2'
    kill $2
    kill -9 $2
fi

set a=`ps $PS_ARGS | grep com.panda.mouse:i`;
if [ $2 ]; then
    echo '3'
    kill $2
    kill -9 $2
fi

Mouse_Path=/sdcard/Android/data/com.panda.mouse/files/scripts

GamePad_Path=/sdcard/Android/data/com.panda.gamepad/files/scripts

TMP_PATH=/data/local/tmp/2

sleep 1

settings put global block_untrusted_touches 0
mkdir -p $TMP_PATH

if [ -d $Mouse_Path ]; then
    cp -r -f /sdcard/Android/data/com.panda.mouse/files/scripts/* $TMP_PATH
    cp -r -v -f /sdcard/Android/data/com.panda.mouse/files/scripts/* $TMP_PATH
else
    echo "-1"
fi

if [ -d $GamePad_Path ]; then
    cp -r -f /sdcard/Android/data/com.panda.gamepad/files/scripts/* $TMP_PATH
    cp -r -v -f /sdcard/Android/data/com.panda.gamepad/files/scripts/* $TMP_PATH
else
    echo "-2"
fi

chmod -R 777 $TMP_PATH

sleep 1

sh $TMP_PATH/inject2.sh

echo 'Activation is Done.'
echo '1822979713'