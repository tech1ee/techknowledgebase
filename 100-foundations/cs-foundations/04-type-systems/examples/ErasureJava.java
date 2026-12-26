import java.lang.reflect.*;
import java.util.*;

public final class ErasureJava {
    private static int checks;
    private static void verify(boolean condition, String label) {
        if (!condition) throw new AssertionError(label);
        checks++;
    }
    static final class Box<T> { final T value; Box(T value) { this.value = value; } }
    static final class Bounded<T extends CharSequence> {
        final T value;
        Bounded(T value) { this.value = value; }
        T get() { return value; }
    }
    static final class Declaration { List<String> names; }
    abstract static class TypeRef<T> {
        Type description() {
            // Purposefully supports this fixture's immediate anonymous subclass only.
            return ((ParameterizedType)getClass().getGenericSuperclass()).getActualTypeArguments()[0];
        }
    }
    static <T> TypeRef<List<T>> unknownToken() { return new TypeRef<List<T>>() {}; }
    interface Receiver<T> { void accept(T value); }
    public static final class StringReceiver implements Receiver<String> {
        int calls;
        @Override public void accept(String value) { calls++; }
    }
    static final class NeedsArgument { NeedsArgument(String value) {} }
    public static void main(String[] args) throws Exception {
        Class<?> stringBox = new Box<>("text").getClass();
        Class<?> integerBox = new Box<>(7).getClass();
        verify(stringBox == integerBox, "ordinary Box instances share runtime class despite distinct arguments");
        verify(Box.class.getTypeParameters()[0].getName().equals("T"), "declaration still exposes type variable metadata");
        Field field = Declaration.class.getDeclaredField("names");
        verify(field.getType() == List.class, "field raw runtime class is List");
        ParameterizedType signature = (ParameterizedType)field.getGenericType();
        verify(signature.getActualTypeArguments()[0] == String.class, "field generic signature retains declared String argument");
        Method bounded = Bounded.class.getDeclaredMethod("get");
        verify(bounded.getReturnType() == CharSequence.class, "bounded method erases to first upper bound");
        TypeVariable<?> variable = (TypeVariable<?>)bounded.getGenericReturnType();
        verify(variable.getName().equals("T") && variable.getBounds()[0] == CharSequence.class,
               "generic method metadata keeps variable and bound");
        TypeRef<List<String>> token = new TypeRef<List<String>>() {};
        ParameterizedType list = (ParameterizedType)token.description();
        verify(list.getRawType() == List.class && list.getActualTypeArguments()[0] == String.class,
               "anonymous subclass captures declared nested type description");
        TypeRef<List<String>> unresolved = ErasureJava.<String>unknownToken();
        Type nested = ((ParameterizedType)unresolved.description()).getActualTypeArguments()[0];
        verify(nested instanceof TypeVariable<?>, "generic helper captures T rather than caller's inferred String");
        verify(((TypeVariable<?>)nested).getGenericDeclaration() instanceof Method,
               "unresolved variable belongs to helper method declaration");
        verify(String[].class.getComponentType() == String.class, "reference array retains actual component class");
        verify(int[].class != (Object)Integer[].class && int[].class.getComponentType() == int.class,
               "primitive and boxed arrays have different runtime class/component types");
        verify(!int.class.isInstance(Integer.valueOf(1)) && Integer.class.isInstance(Integer.valueOf(1)),
               "primitive Class token cannot recognize boxed object via isInstance");
        Method bridge = Arrays.stream(StringReceiver.class.getDeclaredMethods()).filter(Method::isBridge).findFirst().orElseThrow();
        verify(bridge.isSynthetic() && bridge.getParameterTypes()[0] == Object.class,
               "compiler emits synthetic Object-parameter bridge for generic receiver override");
        StringReceiver receiver = new StringReceiver();
        bridge.invoke(receiver, "accepted");
        verify(receiver.calls == 1, "bridge dispatches valid String to actual override");
        try {
            bridge.invoke(receiver, Integer.valueOf(7));
            throw new AssertionError("invalid bridge argument accepted");
        } catch (InvocationTargetException expected) {
            verify(expected.getCause() instanceof ClassCastException, "bridge checks incompatible Object before String override");
        }
        verify(receiver.calls == 1, "rejected bridge argument does not call override");
        bridge.invoke(receiver, (Object)null);
        verify(receiver.calls == 2, "bridge cast admits null and is not a non-null contract check");
        try {
            NeedsArgument.class.getDeclaredConstructor();
            throw new AssertionError("invented no-argument constructor");
        } catch (NoSuchMethodException expected) { checks++; }
        System.out.println("{\"checks\":"+checks+",\"result\":\"OK\"}");
    }
}
