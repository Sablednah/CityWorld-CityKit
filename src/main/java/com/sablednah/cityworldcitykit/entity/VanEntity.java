package com.sablednah.cityworldcitykit.entity;

import com.sablednah.cityworldcitykit.KitEntities;

import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.TypedEntityData;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

import org.jspecify.annotations.Nullable;

/**
 * A van (owner, 2026-12-30: "can we add drivable vans as well as cars - love the van model"): the parked van's shape and
 * paints on the car's wheels, driven as the car is and by the same settings. It has a paint, which it keeps: one picked up
 * is the same van when it is stood again. A new one's is dealt as the parked vans' are.
 */
public class VanEntity extends CarEntity {

    /** Its paint, by its place in {@link VanPaints#NAMES}. */
    private static final EntityDataAccessor<Integer> PAINT = SynchedEntityData.defineId(VanEntity.class, EntityDataSerializers.INT);
    /** Its paint's name, as it is saved and as CityWorld gives it (data/cityworld_citykit/cityworld/vehicle/van.json). */
    private static final String PAINT_TAG = "Paint";

    public VanEntity(EntityType<? extends VanEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(PAINT, 0);
    }

    public String paint() {
        return VanPaints.NAMES.get(Mth.clamp(entityData.get(PAINT), 0, VanPaints.NAMES.size() - 1));
    }

    @Override
    @SuppressWarnings("deprecation") // (to be overridden, not called: the game's note on it)
    public @Nullable SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty,
            EntitySpawnReason reason, @Nullable SpawnGroupData group) {
        int all = 0;
        for (int weight : VanPaints.WEIGHTS)
            all += weight;
        int at = level.getRandom().nextInt(all), paint = 0;
        while (at >= VanPaints.WEIGHTS[paint])
            at -= VanPaints.WEIGHTS[paint++];
        entityData.set(PAINT, paint); // (what its item remembers is laid over it after this)
        return super.finalizeSpawn(level, difficulty, reason, group);
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.putString(PAINT_TAG, paint());
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        int paint = VanPaints.NAMES.indexOf(input.getStringOr(PAINT_TAG, ""));
        if (paint >= 0)
            entityData.set(PAINT, paint);
    }

    @Override
    protected ItemStack asItem() {
        ItemStack stack = new ItemStack(KitEntities.VAN_ITEM.get());
        CompoundTag kept = new CompoundTag();
        kept.putString(PAINT_TAG, paint());
        stack.set(DataComponents.ENTITY_DATA, TypedEntityData.of(KitEntities.VAN.get(), kept));
        return stack;
    }

    @Override
    protected double seat() {
        return 0.0; // (further forward than a car's: behind its seats is the wall of its box)
    }
}
