#include "FfiJniLab.h"
#include <pthread.h>
static void reject(JNIEnv *env, const char *kind, const char *message) {
    jclass cls=(*env)->FindClass(env,kind);
    if(cls) { (*env)->ThrowNew(env,cls,message); (*env)->DeleteLocalRef(env,cls); }
}
JNIEXPORT jbyteArray JNICALL Java_FfiJniLab_modifiedBytes(JNIEnv *env,jclass cls,jstring text) {
    (void)cls;
    if(!text) { reject(env,"java/lang/IllegalArgumentException","text required");return NULL; }
    if((*env)->GetStringLength(env,text)>1024) {
        reject(env,"java/lang/IllegalArgumentException","string outside lab bound");return NULL;
    }
    /* Java17 API, bounded fixture strings: modified UTF length fits jsize. */
    jsize length=(*env)->GetStringUTFLength(env,text);
    const char *bytes=(*env)->GetStringUTFChars(env,text,NULL);
    if(!bytes) return NULL;
    jbyteArray output=(*env)->NewByteArray(env,length);
    if(output) (*env)->SetByteArrayRegion(env,output,0,length,(const jbyte*)bytes);
    (*env)->ReleaseStringUTFChars(env,text,bytes);
    return output;
}
static jmethodID callback_method(JNIEnv *env,jobject callback) {
    if(!callback) { reject(env,"java/lang/IllegalArgumentException","callback required");return NULL; }
    jclass cls=(*env)->GetObjectClass(env,callback);
    if(!cls) return NULL;
    jmethodID id=(*env)->GetMethodID(env,cls,"onValue","(I)I");
    (*env)->DeleteLocalRef(env,cls);
    return id;
}
JNIEXPORT jint JNICALL Java_FfiJniLab_visit(JNIEnv *env,jclass cls,jobject callback,jint count) {
    (void)cls;
    if(count<0 || count>1000) { reject(env,"java/lang/IllegalArgumentException","count outside lab bound");return 0; }
    jmethodID id=callback_method(env,callback);if(!id)return 0;
    jint total=0;
    for(jint i=0;i<count;++i) {
        jint value=(*env)->CallIntMethod(env,callback,id,i);
        if((*env)->ExceptionCheck(env))return 0;
        total+=value;
    }
    return total;
}
struct Work { JavaVM *vm; jobject callback; jmethodID id; jobject error; jint result; int failed; };
static void *run_worker(void *raw) {
    struct Work *w=raw;JNIEnv *env=NULL;
    if((*w->vm)->AttachCurrentThread(w->vm,(void**)&env,NULL)!=JNI_OK){w->failed=1;return NULL;}
    w->result=(*env)->CallIntMethod(env,w->callback,w->id,(jint)21);
    if((*env)->ExceptionCheck(env)) {
        jthrowable local=(*env)->ExceptionOccurred(env);
        (*env)->ExceptionClear(env);
        w->error=(*env)->NewGlobalRef(env,local);
        (*env)->DeleteLocalRef(env,local);
        if(!w->error) { w->failed=1;(*env)->ExceptionClear(env); }
    }
    if((*w->vm)->DetachCurrentThread(w->vm)!=JNI_OK)w->failed=1;
    return NULL;
}
JNIEXPORT jint JNICALL Java_FfiJniLab_worker(JNIEnv *env,jclass cls,jobject callback) {
    (void)cls;struct Work w={0};
    w.id=callback_method(env,callback);if(!w.id)return 0;
    if((*env)->GetJavaVM(env,&w.vm)!=JNI_OK) { reject(env,"java/lang/RuntimeException","VM unavailable");return 0; }
    w.callback=(*env)->NewGlobalRef(env,callback);if(!w.callback)return 0;
    pthread_t thread;
    if(pthread_create(&thread,NULL,run_worker,&w)) {
        (*env)->DeleteGlobalRef(env,w.callback);
        reject(env,"java/lang/RuntimeException","worker creation failed");return 0;
    }
    /* A successfully created joinable thread has exactly one owner/join. */
    if(pthread_join(thread,NULL)) __builtin_trap();
    (*env)->DeleteGlobalRef(env,w.callback);
    if(w.error) { (*env)->Throw(env,(jthrowable)w.error);(*env)->DeleteGlobalRef(env,w.error);return 0; }
    if(w.failed) { reject(env,"java/lang/RuntimeException","worker JNI operation failed");return 0; }
    return w.result;
}
