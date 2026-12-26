package com.example.core.api;

import com.example.core.impl.Engine;

public final class Calculator {
    private Calculator() {}
    public static int add(int left, int right) {
        return Engine.add(left, right);
    }
}
