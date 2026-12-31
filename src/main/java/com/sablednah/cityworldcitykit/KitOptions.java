package com.sablednah.cityworldcitykit;

import com.sablednah.cityworldcitykit.platform.ForgeConfigSpec;

/**
 * The server's choices (config/cityworld_citykit-common.toml), named for what they do. Every gameplay number of the
 * mod is here, and what is written below is only its default.
 */
public final class KitOptions {

    private KitOptions() {
    }

    public static final ForgeConfigSpec SPEC;
    public static final ForgeConfigSpec.BooleanValue ATM_WITHDRAW;
    public static final ForgeConfigSpec.DoubleValue ATM_EMERALD_PRICE;
    /** The car (entity/CarEntity): speeds in blocks a tick, the steering in degrees a tick. */
    public static final ForgeConfigSpec.DoubleValue CAR_TOP_SPEED;
    public static final ForgeConfigSpec.DoubleValue CAR_ACCELERATION;
    public static final ForgeConfigSpec.DoubleValue CAR_BRAKING;
    public static final ForgeConfigSpec.DoubleValue CAR_STEERING;
    /** The trains (entity/TrainEntity): speeds in blocks a tick, the coupling in blocks, the wait in ticks. */
    public static final ForgeConfigSpec.DoubleValue TRAIN_TOP_SPEED;
    public static final ForgeConfigSpec.DoubleValue TRAIN_ACCELERATION;
    public static final ForgeConfigSpec.DoubleValue TRAIN_BRAKING;
    public static final ForgeConfigSpec.DoubleValue TRAIN_COUPLING_LENGTH;
    public static final ForgeConfigSpec.BooleanValue TRAIN_AUTOMATIC;
    public static final ForgeConfigSpec.DoubleValue TRAIN_CRUISE_SPEED;
    public static final ForgeConfigSpec.IntValue TRAIN_STATION_DWELL;
    public static final ForgeConfigSpec.DoubleValue TRAIN_COUPLING_REACH;
    public static final ForgeConfigSpec.BooleanValue TRAIN_START_AUTOMATIC;
    public static final ForgeConfigSpec.IntValue TRAIN_BLOCKED_PATIENCE;
    public static final ForgeConfigSpec.IntValue TRAIN_EDGE_WAIT;
    /** The rooms' pieces (block/OvenBlockEntity, block/VariantBlock). */
    public static final ForgeConfigSpec.DoubleValue OVEN_FUEL_SHARE;
    public static final ForgeConfigSpec.BooleanValue STYLE_BY_HAND;
    /** The chemicals (fluid/Chemicals): ticks to a block, and how much of a full block's 8 is lost on the way. */
    public static final ForgeConfigSpec.IntValue CHEMICAL_FLOW_DELAY;
    public static final ForgeConfigSpec.IntValue CHEMICAL_FLOW_LOSS;

    static {
        ForgeConfigSpec.Builder builder = new ForgeConfigSpec.Builder();
        builder.comment("The cash machine. It needs SableCraft Standards (or an economy registered with it) to do anything.")
                .translation("cityworld_citykit.configuration.atm").push("atm");
        ATM_WITHDRAW = builder
                .comment("Withdraw: a cash machine sells an emerald for money from the player's balance. Off: it only shows the balance.")
                .translation("cityworld_citykit.configuration.atmWithdraw")
                .define("withdraw", true);
        ATM_EMERALD_PRICE = builder.comment("What one emerald costs at a cash machine.")
                .translation("cityworld_citykit.configuration.atmEmeraldPrice")
                .defineInRange("emeraldPrice", 100.0, 0.0, 1.0E9);
        builder.pop();
        builder.comment("The car and the van.").translation("cityworld_citykit.configuration.car").push("car");
        CAR_TOP_SPEED = builder
                .comment("A car's or a van's top speed, in blocks a tick (0.6 is 12 blocks a second; a sprinting player does 5.6).")
                .translation("cityworld_citykit.configuration.carTopSpeed")
                .defineInRange("topSpeed", 0.6, 0.05, 1.5);
        CAR_ACCELERATION = builder.comment("How much speed a tick of throttle adds, in blocks a tick.")
                .translation("cityworld_citykit.configuration.carAcceleration")
                .defineInRange("acceleration", 0.018, 0.001, 0.2);
        CAR_BRAKING = builder.comment("How much speed a tick of braking takes off, in blocks a tick.")
                .translation("cityworld_citykit.configuration.carBraking")
                .defineInRange("braking", 0.05, 0.001, 0.5);
        CAR_STEERING = builder
                .comment("How far a car turns in a tick with the wheel hard over, in degrees, once it is moving at a fair speed.")
                .translation("cityworld_citykit.configuration.carSteering")
                .defineInRange("steering", 4.5, 0.5, 15.0);
        builder.pop();
        builder.comment("The metro and mainline trains.").translation("cityworld_citykit.configuration.trains").push("trains");
        // (no faster than 0.8: a minecart is steered by the rail it starts a tick on, and one that crosses a whole
        // block in a tick runs straight past a corner)
        TRAIN_TOP_SPEED = builder
                .comment("A train's top speed with a driver, in blocks a tick (a minecart's is 0.4, which is 8 blocks a second).")
                .translation("cityworld_citykit.configuration.trainTopSpeed")
                .defineInRange("topSpeed", 0.6, 0.05, 0.8);
        TRAIN_ACCELERATION = builder.comment("How much speed a tick of throttle adds, in blocks a tick.")
                .translation("cityworld_citykit.configuration.trainAcceleration")
                .defineInRange("acceleration", 0.01, 0.001, 0.2);
        TRAIN_BRAKING = builder
                .comment("How much speed a tick of braking takes off, in blocks a tick: the driver's brake, a train nobody is driving,",
                        "and a train in automatic mode coming to a stop.")
                .translation("cityworld_citykit.configuration.trainBraking")
                .defineInRange("braking", 0.03, 0.001, 0.5);
        TRAIN_COUPLING_LENGTH = builder
                .comment("How far apart coupled vehicles ride, middle to middle, in blocks (CityWorld parks them 3.35 apart).")
                .translation("cityworld_citykit.configuration.trainCouplingLength")
                .defineInRange("couplingLength", 3.35, 1.0, 8.0);
        TRAIN_AUTOMATIC = builder
                .comment("Automatic mode: a train can be switched to run by itself (the driver's jump key).",
                        "It stops over a block of #cityworld_citykit:station_stop or station_terminus under its rail and at the middle of a",
                        "platform (#cityworld_citykit:platform_edge beside its rail), waits, and goes on; at the end of the line it goes back.",
                        "Off: every train is driven by hand.")
                .translation("cityworld_citykit.configuration.trainAutomatic")
                .define("automatic", true);
        TRAIN_CRUISE_SPEED = builder
                .comment("The speed a train in automatic mode runs at, in blocks a tick (never more than the top speed).")
                .translation("cityworld_citykit.configuration.trainCruiseSpeed")
                .defineInRange("cruiseSpeed", 0.4, 0.05, 0.8);
        TRAIN_STATION_DWELL = builder
                .comment("How long a train in automatic mode waits at a station and at the end of the line, in ticks (20 to a second).")
                .translation("cityworld_citykit.configuration.trainStationDwell")
                .defineInRange("stationDwell", 200, 0, 12000);
        // (no further than 12: a coupling parts when the one ahead is more than 12 blocks off)
        TRAIN_COUPLING_REACH = builder
                .comment("Coupling by hand: how near the free end of a train a vehicle must be to be coupled to it, in blocks, middle to",
                        "middle (about a coupling's length and a half). A train's item used on a rail this near the end of a train on the",
                        "same track joins it; sneak and use a loose carriage to couple it, or a coupled vehicle to let it go.")
                .translation("cityworld_citykit.configuration.trainCouplingReach")
                .defineInRange("couplingReach", 5.0, 1.0, 12.0);
        TRAIN_START_AUTOMATIC = builder
                .comment("A train a world generator parked (CityWorld's, at a station or in a subway hall) starts in automatic mode the first",
                        "time it is loaded: it waits one station's wait and sets off. Off: it stands until someone drives or switches it.",
                        "It changes nothing for a train that has been loaded before, nor for one a player stands. Needs automatic mode on.")
                .translation("cityworld_citykit.configuration.trainStartAutomatic")
                .define("startAutomatic", true);
        TRAIN_BLOCKED_PATIENCE = builder
                .comment("How long a train in automatic mode stands behind another train in its way before it goes back the way it came,",
                        "in ticks (20 to a second). Keep it longer than the wait at a station, or a train turns back from one that is only",
                        "waiting there. 0: it never turns back, and two trains that meet on one track stand there for good.")
                .translation("cityworld_citykit.configuration.trainBlockedPatience")
                .defineInRange("blockedPatience", 600, 0, 72000);
        TRAIN_EDGE_WAIT = builder
                .comment("How long a train in automatic mode stands at the edge of the area the server is running (the simulation",
                        "distance round the players) before it goes back the way it came, in ticks (20 to a second): so the trains",
                        "near a player run to and fro through the stations there. 0: it stays at the edge until a player comes nearer.")
                .translation("cityworld_citykit.configuration.trainEdgeWait")
                .defineInRange("edgeWait", 100, 0, 72000);
        builder.pop();
        builder.comment("Kitchens, bathrooms, shops and offices: the pieces a room is fitted out with.")
                .translation("cityworld_citykit.configuration.rooms").push("rooms");
        OVEN_FUEL_SHARE = builder
                .comment("An oven cooks what a smoker cooks, at a smoker's speed. This is how long a piece of fuel lasts in it, as a share of",
                        "its time in a furnace (a smoker's is a half).")
                .translation("cityworld_citykit.configuration.ovenFuelShare")
                .defineInRange("ovenFuelShare", 0.5, 0.05, 4.0);
        STYLE_BY_HAND = builder
                .comment("Using a piece that comes in several looks (a shelf's stock, a rail's clothes, a towel rail's towels, a whiteboard,",
                        "a desk's phone, mug or folders) with an empty hand changes its look; a coffee machine's, with a sneak.",
                        "Off: only commands and creative tools do.")
                .translation("cityworld_citykit.configuration.styleByHand")
                .define("styleByHand", true);
        builder.pop();
        builder.comment("The coloured liquids of an industrial city's vats and silos.")
                .translation("cityworld_citykit.configuration.chemicals").push("chemicals");
        CHEMICAL_FLOW_DELAY = builder
                .comment("How long a chemical takes to run on by one block, in ticks (20 to a second). Water takes 5, lava 30.")
                .translation("cityworld_citykit.configuration.chemicalFlowDelay")
                .defineInRange("flowDelay", 15, 1, 200);
        CHEMICAL_FLOW_LOSS = builder
                .comment("How much a chemical thins with each block it runs, of the 8 a full block has. Water thins by 1 and runs 7 blocks,",
                        "lava by 2 and runs 3.")
                .translation("cityworld_citykit.configuration.chemicalFlowLoss")
                .defineInRange("flowLoss", 2, 1, 7);
        builder.pop();
        SPEC = builder.build();
    }

    public static boolean atmWithdraw() {
        try {
            return ATM_WITHDRAW.get();
        } catch (IllegalStateException notYet) {
            return true;
        }
    }

    public static double atmEmeraldPrice() {
        return number(ATM_EMERALD_PRICE, 100.0);
    }

    public static double carTopSpeed() {
        return number(CAR_TOP_SPEED, 0.6);
    }

    public static double carAcceleration() {
        return number(CAR_ACCELERATION, 0.018);
    }

    public static double carBraking() {
        return number(CAR_BRAKING, 0.05);
    }

    public static double carSteering() {
        return number(CAR_STEERING, 4.5);
    }

    public static double trainTopSpeed() {
        return number(TRAIN_TOP_SPEED, 0.6);
    }

    public static double trainAcceleration() {
        return number(TRAIN_ACCELERATION, 0.01);
    }

    public static double trainBraking() {
        return number(TRAIN_BRAKING, 0.03);
    }

    public static double trainCouplingLength() {
        return number(TRAIN_COUPLING_LENGTH, 3.35);
    }

    public static boolean trainAutomatic() {
        try {
            return TRAIN_AUTOMATIC.get();
        } catch (IllegalStateException notYet) {
            return true;
        }
    }

    public static double trainCruiseSpeed() {
        return number(TRAIN_CRUISE_SPEED, 0.4);
    }

    public static int trainStationDwell() {
        try {
            return TRAIN_STATION_DWELL.get();
        } catch (IllegalStateException notYet) {
            return 200;
        }
    }

    public static double trainCouplingReach() {
        return number(TRAIN_COUPLING_REACH, 5.0);
    }

    public static boolean trainsStartAutomatic() {
        try {
            return TRAIN_START_AUTOMATIC.get();
        } catch (IllegalStateException notYet) {
            return true;
        }
    }

    public static int trainBlockedPatience() {
        try {
            return TRAIN_BLOCKED_PATIENCE.get();
        } catch (IllegalStateException notYet) {
            return 600;
        }
    }

    public static int trainEdgeWait() {
        try {
            return TRAIN_EDGE_WAIT.get();
        } catch (IllegalStateException notYet) {
            return 100;
        }
    }

    public static double ovenFuelShare() {
        return number(OVEN_FUEL_SHARE, 0.5);
    }

    public static boolean styleByHand() {
        try {
            return STYLE_BY_HAND.get();
        } catch (IllegalStateException notYet) {
            return true;
        }
    }

    public static int chemicalFlowDelay() {
        return whole(CHEMICAL_FLOW_DELAY, 15);
    }

    public static int chemicalFlowLoss() {
        return whole(CHEMICAL_FLOW_LOSS, 2);
    }

    private static int whole(ForgeConfigSpec.IntValue value, int unread) {
        try {
            return value.get();
        } catch (IllegalStateException notYet) {
            return unread;
        }
    }

    /** A number of the config, or our default before the config is read. */
    private static double number(ForgeConfigSpec.DoubleValue value, double unread) {
        try {
            return value.get();
        } catch (IllegalStateException notYet) {
            return unread;
        }
    }
}
