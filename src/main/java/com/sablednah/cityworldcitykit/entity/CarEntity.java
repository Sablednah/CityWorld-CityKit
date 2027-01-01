package com.sablednah.cityworldcitykit.entity;

import com.sablednah.cityworldcitykit.KitEntities;
import com.sablednah.cityworldcitykit.KitOptions;

import net.minecraft.core.BlockPos;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.vehicle.DismountHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import org.jetbrains.annotations.Nullable;

/**
 * A car (owner's brief, 2026-12-26: "Cars (like the hover car but wheeled - can use those as base to start)").
 * Cut down from CityWorld: Cyberpunk's hover car: use it to get in, a second player may ride beside the driver, hit
 * it to pick it up, no fuel and no harm. What is different is that it has wheels, and drives as a thing on wheels:
 *
 * <ul>
 * <li>It is steered with the keys, not by where the driver looks, and only as it moves: the wheel hard over at a
 * standstill does nothing, and in reverse the tail swings the other way. The driver's view turns with the car, as
 * a boat's rider's does.</li>
 * <li>Its tyres grip: its speed is along its nose and nowhere else, so it does not slide through a corner, and it
 * slows by itself when the throttle is let go.</li>
 * <li>It stays on the ground: it climbs half a block (a kerb, a slab, a bridge's ramp) and no more, and where the
 * road falls away by as little it is set down onto it, so it comes over the crown of a bridge without leaving the
 * deck.</li>
 * </ul>
 *
 * <p>CityWorld parks them through its vehicle registry (data/cityworld_citykit/cityworld/vehicle/car.json).</p>
 */
public class CarEntity extends Mob {

    /**
     * The numbers it drives by (KitOptions, the server's config), told to clients through the entity: a car with
     * a player at the wheel is moved by that player's game, which has the server's settings only if it is sent
     * them. In blocks a tick and degrees a tick.
     */
    private static final EntityDataAccessor<Float> TOP_SPEED = SynchedEntityData.defineId(CarEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> ACCELERATION = SynchedEntityData.defineId(CarEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> BRAKING = SynchedEntityData.defineId(CarEntity.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> STEERING = SynchedEntityData.defineId(CarEntity.class, EntityDataSerializers.FLOAT);

    public CarEntity(EntityType<? extends CarEntity> type, Level level) {
        super(type, level);
        setMaxUpStep((float) STEP); // (1.20.1: a step height of its own, where the later lines give it an attribute)
    }

    @Override
    protected float getStandingEyeHeight(net.minecraft.world.entity.Pose pose, EntityDimensions size) {
        return 1.4F; // (1.20.1: the later lines' type builder says this, eyeHeight)
    }

    public static AttributeSupplier.Builder createAttributes() {
        // (a step of 0.6: a kerb and a slab are half a block; a whole block is a wall to a car)
        return Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 20.0).add(Attributes.MOVEMENT_SPEED, 0.3)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(TOP_SPEED, 0.6F);
        entityData.define(ACCELERATION, 0.018F);
        entityData.define(BRAKING, 0.05F);
        entityData.define(STEERING, 4.5F);
    }

    // ---- driving -----------------------------------------------------------------------------------------------

    /** The most it climbs or is set down in one go, in blocks. */
    private static final double STEP = 0.6;
    /** What a tick of rolling with the throttle let go keeps of its speed, and the speed under which it stands. */
    private static final double ROLL = 0.96, STILL = 0.004;
    /** Its speed backwards, as a share of its top speed. */
    private static final double REVERSE = 0.35;
    /** The speed (a share of top) at which the wheel turns it fully: slower, it turns less. */
    private static final double BITE = 0.3;
    /** What is left of its speed when it runs into something. */
    private static final double CRASH = 0.2;

    @Override
    public LivingEntity getControllingPassenger() {
        return getFirstPassenger() instanceof Player player ? player : null;
    }

    @Override
    protected void tickRidden(Player driver, Vec3 input) {
        super.tickRidden(driver, input);
        // the wheel: left is the A key. It turns the car by as much as the car is moving, and backwards the other way
        Vec3 speed = getDeltaMovement();
        float yaw = getYRot() * Mth.DEG_TO_RAD;
        double along = speed.x * -Mth.sin(yaw) + speed.z * Mth.cos(yaw);
        double bite = Mth.clamp(along / (entityData.get(TOP_SPEED) * BITE), -1.0, 1.0);
        float turn = (float) (-driver.xxa * entityData.get(STEERING) * bite);
        if (turn != 0) {
            setRot(getYRot() + turn, 0);
            // the driver's view goes round with the car: left alone they would be looking out of the side window
            driver.setYRot(driver.getYRot() + turn);
            driver.setYHeadRot(driver.getYHeadRot() + turn);
        }
        yBodyRot = yHeadRot = getYRot();
    }

    @Override
    public void travel(Vec3 input) {
        if (!(getControllingPassenger() instanceof Player)) {
            super.travel(input); // nobody at the wheel: it stands, or falls, as any mob does
            return;
        }
        double top = entityData.get(TOP_SPEED), push = entityData.get(ACCELERATION), brake = entityData.get(BRAKING);
        float yaw = getYRot() * Mth.DEG_TO_RAD;
        double fx = -Mth.sin(yaw), fz = Mth.cos(yaw);
        Vec3 speed = getDeltaMovement();
        // only its speed along its nose is kept: tyres do not slide sideways
        double along = speed.x * fx + speed.z * fz;
        if (input.z > 0)
            along = along < 0 ? Math.min(0, along + brake) : Math.min(top, along + push * input.z);
        else if (input.z < 0)
            along = along > 0 ? Math.max(0, along - brake) : Math.max(-top * REVERSE, along - push * 0.5);
        else {
            along *= ROLL;
            if (Math.abs(along) < STILL)
                along = 0;
        }
        boolean wasOnGround = onGround();
        // (it falls as any mob does: the game's own gravity and its drag, so a drop has a top speed)
        setDeltaMovement(fx * along, (speed.y - 0.08) * 0.98, fz * along);
        move(MoverType.SELF, getDeltaMovement());
        if (horizontalCollision)
            setDeltaMovement(getDeltaMovement().multiply(CRASH, 1, CRASH)); // a wall takes most of it
        // It was on the road and now is in the air, with road no more than a step below: set down onto it. Without
        // this a car coming over the crown of a bridge, or down its ramp of half steps, leaves the deck at each one
        // and lands further on.
        if (wasOnGround && !onGround() && !level().noCollision(this, getBoundingBox().move(0, -STEP, 0)))
            move(MoverType.SELF, new Vec3(0, -STEP, 0));
    }

    @Override
    protected Vec3 getRiddenInput(Player driver, Vec3 input) {
        return new Vec3(0, 0, driver.zza); // the throttle and the brake; the wheel is tickRidden's
    }

    @Override
    protected float getRiddenSpeed(Player driver) {
        return (float) getAttributeValue(Attributes.MOVEMENT_SPEED);
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (player.isSecondaryUseActive() || getPassengers().size() >= 2)
            return InteractionResult.PASS;
        // whoever gets in is turned to face the way the car does, so their first look is out of the windscreen
        if (!level().isClientSide() && player.startRiding(this)
                && player instanceof net.minecraft.server.level.ServerPlayer rider)
            com.sablednah.cityworldcitykit.compat.Turn.face(rider, getYRot()); // the yaw set, the pitch as it is
        return InteractionResult.sidedSuccess(level().isClientSide());
    }

    @Override
    protected boolean canAddPassenger(Entity passenger) {
        return getPassengers().size() < 2;
    }

    /**
     * 1.20.1: no attachment points on this line, so the rider is put on the seat here. A player's own riding offset is
     * -0.35, where the later lines lower a player 0.6: with that made up they sit as deep in the seat as there.
     */
    @Override
    protected void positionRider(Entity passenger, Entity.MoveFunction move) {
        if (!hasPassenger(passenger))
            return;
        Vec3 seat = seatOf(passenger);
        move.accept(passenger, getX() + seat.x, getY() + seat.y + passenger.getMyRidingOffset()
                - (passenger instanceof Player ? 0.25 : 0.0), getZ() + seat.z);
    }

    private Vec3 seatOf(Entity passenger) {
        // two seats abreast, the driver on the right, where the model's steering wheel is (the model's seats are
        // half a block either side of its middle and half a block back, their cushions half a block up)
        float side = getPassengers().indexOf(passenger) <= 0 ? -0.5F : 0.5F;
        return new Vec3(side, 0.5, seat()).yRot(-getYRot() * Mth.DEG_TO_RAD);
    }

    /** How far ahead of its middle its two seats are, in blocks. */
    protected double seat() {
        return -0.5;
    }

    // ---- getting out ---------------------------------------------------------------------------------------------

    /** How far past the car's side one who got out stands, and how far up and down the car a place is looked for, in blocks. */
    private static final double CLEAR = 0.1;
    private static final double[] ALONG = {0, -1, 1, -2, 2};

    /**
     * Where one who gets out is put: on the ground beside their own door, else beside the other one, else behind or in
     * front of the car. (A mob that says nothing puts its rider on top of itself: on the car's roof.)
     */
    @Override
    public Vec3 getDismountLocationForPassenger(LivingEntity rider) {
        float yaw = getYRot() * Mth.DEG_TO_RAD;
        Vec3 ahead = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw)), right = new Vec3(-ahead.z, 0, ahead.x);
        int door = rider.position().subtract(position()).dot(right) < 0 ? -1 : 1;
        // (the car's box does not turn with it: seen corner on it reaches further out than its side)
        double out = (getBbWidth() * (Math.abs(ahead.x) + Math.abs(ahead.z)) + rider.getBbWidth() * Mth.SQRT_OF_TWO) / 2 + CLEAR;
        for (int side : new int[] {door, -door})
            for (double along : ALONG) {
                Vec3 place = standing(rider, right.scale(side * out).add(ahead.scale(seat() + along)));
                if (place != null)
                    return place;
            }
        for (int end : new int[] {-1, 1}) {
            Vec3 place = standing(rider, ahead.scale(end * (out + 1)));
            if (place != null)
                return place;
        }
        return super.getDismountLocationForPassenger(rider);
    }

    /** Where they would stand that far from the car's middle, a block up to two down, or null: no floor, no room, or it hurts. */
    private @Nullable Vec3 standing(LivingEntity rider, Vec3 off) {
        double x = getX() + off.x, z = getZ() + off.z;
        for (int down = -1; down <= 2; down++) {
            BlockPos feet = BlockPos.containing(x, getY() + 0.01 - down, z);
            double floor = level().getBlockFloorHeight(feet);
            if (!DismountHelper.isBlockFloorValid(floor) || rider.getType().isBlockDangerous(level().getBlockState(feet))
                    || rider.getType().isBlockDangerous(level().getBlockState(feet.below())))
                continue;
            Vec3 place = new Vec3(x, feet.getY() + floor, z);
            for (Pose pose : rider.getDismountPoses())
                if (DismountHelper.canDismountTo(level(), place, rider, pose)) {
                    rider.setPose(pose);
                    return place;
                }
        }
        return null;
    }

    // ---- wheels ------------------------------------------------------------------------------------------------

    /** A wheel's radius in blocks (the model's are four pixels: scripts/gen_kit.py). */
    private static final float WHEEL_RADIUS = 4.0F / 16;

    private float spin, spinO;

    @Override
    public void tick() {
        super.tick();
        // a machine's body points where it does (a client works a mob's body turn out for itself, and for one that
        // stands still it does not)
        yBodyRot = yHeadRot = getYRot();
        if (level() instanceof ServerLevel && (tickCount & 63) == 1) {
            // the server's settings, told to clients only when one has changed
            set(TOP_SPEED, KitOptions.carTopSpeed());
            set(ACCELERATION, KitOptions.carAcceleration());
            set(BRAKING, KitOptions.carBraking());
            set(STEERING, KitOptions.carSteering());
        }
        // its wheels turn by how far it went along its nose this tick, on both sides, from where the car is
        float yaw = getYRot() * Mth.DEG_TO_RAD;
        double along = (getX() - xo) * -Mth.sin(yaw) + (getZ() - zo) * Mth.cos(yaw);
        spinO = spin;
        spin += (float) (along / WHEEL_RADIUS);
    }

    private void set(EntityDataAccessor<Float> key, double value) {
        if (entityData.get(key) != (float) value)
            entityData.set(key, (float) value);
    }

    /** How far its wheels have turned, in radians: forward is up. */
    public float spin(float partialTick) {
        return Mth.lerp(partialTick, spinO, spin);
    }

    // ---- a thing, not a creature -------------------------------------------------------------------------------

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (level().isClientSide())
            return false;
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY))
            return super.hurt(source, amount);
        if (source.getEntity() instanceof Player player && source.getDirectEntity() == player) {
            // hit by hand: picked up, as a boat is
            ejectPassengers();
            if (!player.getAbilities().instabuild)
                spawnAtLocation(asItem());
            discard();
            return true;
        }
        return false;
    }

    @Override
    public ItemStack getPickResult() {
        return asItem();
    }

    /** It in the hand. */
    protected ItemStack asItem() {
        return new ItemStack(KitEntities.CAR_ITEM.get());
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean canBeAffected(net.minecraft.world.effect.MobEffectInstance effect) {
        return false;
    }

    @Override
    public boolean fireImmune() {
        return true;
    }

    @Override
    public boolean canBreatheUnderwater() {
        return true;
    }
}
