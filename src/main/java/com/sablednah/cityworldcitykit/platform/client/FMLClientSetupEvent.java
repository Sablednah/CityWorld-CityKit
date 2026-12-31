package com.sablednah.cityworldcitykit.platform.client;

/** The client's step after everything is registered. */
public final class FMLClientSetupEvent {

    public void enqueueWork(Runnable work) {
        work.run();
    }
}
