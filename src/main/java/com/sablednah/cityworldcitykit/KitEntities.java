package com.sablednah.cityworldcitykit;

import com.sablednah.cityworldcitykit.entity.CarEntity;
import com.sablednah.cityworldcitykit.entity.SeatEntity;
import com.sablednah.cityworldcitykit.entity.TrainEntity;
import com.sablednah.cityworldcitykit.entity.TrainItem;
import com.sablednah.cityworldcitykit.entity.VanEntity;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.SpawnEggItem;
import com.sablednah.cityworldcitykit.platform.IEventBus;
import com.sablednah.cityworldcitykit.platform.DeferredSpawnEggItem;
import com.sablednah.cityworldcitykit.platform.EntityAttributeCreationEvent;
import com.sablednah.cityworldcitykit.platform.DeferredHolder;
import com.sablednah.cityworldcitykit.platform.DeferredItem;

/** The mod's vehicles (the car, the van, the trains), and what a sitter sits on. */
public final class KitEntities {

    private KitEntities() {
    }

    public static final com.sablednah.cityworldcitykit.compat.Registers.Entities TYPES =
            new com.sablednah.cityworldcitykit.compat.Registers.Entities(CityKitMod.MODID);

    /**
     * A car: two seats, no fuel (entity/CarEntity). Its place is sent to clients every tick it moves, not every
     * third as a mob's is: a car going by is watched, and at a mob's rate a late packet shows as a hitch (learnt on
     * CityWorld: Cyberpunk's hover car). A parked car sends nothing either way. It has no loot: it cannot be killed
     * by a blow, and one removed by command leaves nothing.
     */
    public static final DeferredHolder<EntityType<?>, EntityType<CarEntity>> CAR = TYPES.registerEntityType("car",
            CarEntity::new, MobCategory.MISC,
            builder -> builder.sized(2.2F, 1.85F).eyeHeight(1.4F).clientTrackingRange(10).updateInterval(1));

    /** The car in the hand: a spawn egg by another picture, so standing one needs no code of its own. */
    public static final DeferredItem<SpawnEggItem> CAR_ITEM = KitBlocks.ITEMS.registerItem("car",
            p -> new DeferredSpawnEggItem(CAR, 0xFFFFFF, 0xFFFFFF, p.stacksTo(1)));

    /** A van (entity/VanEntity): the car's length and width, and as high as its box. */
    public static final DeferredHolder<EntityType<?>, EntityType<VanEntity>> VAN = TYPES.registerEntityType("van",
            VanEntity::new, MobCategory.MISC,
            builder -> builder.sized(2.2F, 2.05F).eyeHeight(1.4F).clientTrackingRange(10).updateInterval(1));

    /** The van in the hand: one that was picked up keeps its paint (VanEntity.asItem). */
    public static final DeferredItem<SpawnEggItem> VAN_ITEM = KitBlocks.ITEMS.registerItem("van",
            p -> new DeferredSpawnEggItem(VAN, 0xFFFFFF, 0xFFFFFF, p.stacksTo(1)));

    /**
     * What a sitter sits on (entity/SeatEntity): never summoned, nothing to see. It has to be a type that saves: the
     * game refuses to mount one that does not ({@code Entity.startRiding}); an empty one removes itself.
     */
    public static final DeferredHolder<EntityType<?>, EntityType<SeatEntity>> SEAT = TYPES.registerEntityType("seat",
            SeatEntity::new, MobCategory.MISC,
            builder -> builder.sized(0.01F, 0.01F).noSummon().clientTrackingRange(8).updateInterval(20));

    /**
     * The trains (entity/TrainEntity): the metro and the mainline, a driving car and a carriage of each, and the
     * item that stands each on a rail. The box the game collides (entity/TrainSizes, generated with the model) is a
     * minecart's width, so a train never stands in the platform beside its rail, and two blocks and a half high, so
     * that a click on its doors from a platform finds it: they are level with the platform, a block over the rail.
     * That height has a price: on a sloping rail the game lifts a minecart a block while it moves it along, so over a
     * slope a train needs three blocks and a half clear, and four and a half where two slopes follow (CityWorld's
     * lowest roof over a track is four, its subway's, whose ramps slope rail after rail, five). A line a player
     * builds under a lower roof stops a train where it would not a minecart. Its name stands over the model's roof,
     * not the box's top. Sent every tick it moves, as the car is: it is ridden, and watched going by. No loot table:
     * broken, it drops its own item.
     */
    public static final java.util.Map<TrainEntity.Kind, DeferredHolder<EntityType<?>, EntityType<TrainEntity>>> TRAINS =
            new java.util.EnumMap<>(TrainEntity.Kind.class);
    public static final java.util.Map<TrainEntity.Kind, DeferredItem<TrainItem>> TRAIN_ITEMS =
            new java.util.EnumMap<>(TrainEntity.Kind.class);
    static {
        for (TrainEntity.Kind kind : TrainEntity.Kind.values()) {
            TRAINS.put(kind, TYPES.registerEntityType(kind.id, (type, level) -> new TrainEntity(type, level, kind),
                    MobCategory.MISC,
                    builder -> builder
                            .sized(com.sablednah.cityworldcitykit.entity.TrainSizes.BOX_WIDE,
                                    com.sablednah.cityworldcitykit.entity.TrainSizes.BOX_HIGH)
                            .nameTagOffset(com.sablednah.cityworldcitykit.entity.TrainSizes.top(kind.id))
                            .clientTrackingRange(10).updateInterval(1)));
            TRAIN_ITEMS.put(kind, KitBlocks.ITEMS.registerItem(kind.id, p -> new TrainItem(kind, p.stacksTo(1))));
        }
    }

    public static void init(IEventBus modEventBus) {
        TYPES.register(modEventBus);
        modEventBus.addListener(EntityAttributeCreationEvent.class, event -> {
            event.put(CAR.get(), CarEntity.createAttributes().build());
            event.put(VAN.get(), CarEntity.createAttributes().build());
        });
    }
}
