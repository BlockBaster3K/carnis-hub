package com.mojang.logging;

import org.apache.logging.log4j.LogManager;
import org.slf4j.Logger;        // в MC 1.20.1 getLogger() возвращает org.slf4j.Logger

public class LogUtils {
    private static final StackWalker STACK_WALKER = StackWalker.getInstance(StackWalker.Option.RETAIN_CLASS_REFERENCE);

    public static Logger getLogger() {
        return LogManager.getLogger(STACK_WALKER.getCallerClass());
    }

    public static Logger getLogger(String name) {
        return LogManager.getLogger(name);
    }
}
