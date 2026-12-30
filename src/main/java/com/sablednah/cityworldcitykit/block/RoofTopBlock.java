package com.sablednah.cityworldcitykit.block;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The cap along a pitched roof's ridge: half a block high, sloping down toward each side whose property is true
 * ({@code north}, {@code south}, {@code east}, {@code west}). Two opposite sides are a ridge, three its hipped end,
 * four a pyramid's tip, none a flat board. CityWorld sets a ridge cap down as it is and lets it read its
 * neighbours; so does a player. It slopes toward a side where the roof below falls away on that side (a stair or a
 * roof block a cell out and a cell down, its high side toward the cap) and not toward a side the ridge runs on
 * along. Where no roof is found under it, it is a ridge along the caps beside it, or across the way its placer
 * looked.
 */
public class RoofTopBlock extends Block {

    public static final MapCodec<RoofTopBlock> CODEC = simpleCodec(RoofTopBlock::new);
    public static final BooleanProperty NORTH = BlockStateProperties.NORTH, SOUTH = BlockStateProperties.SOUTH,
            EAST = BlockStateProperties.EAST, WEST = BlockStateProperties.WEST;
    private static final VoxelShape SHAPE = Block.box(0, 0, 0, 16, 8, 16);

    public RoofTopBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(NORTH, false).setValue(SOUTH, false).setValue(EAST, false)
                .setValue(WEST, false));
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, SOUTH, EAST, WEST);
    }

    private static BooleanProperty side(Direction d) {
        return PipeBlock.PROPERTY_BY_DIRECTION.get(d);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // until a roof or a cap beside it says otherwise: a ridge running the way its placer looks
        Direction look = context.getHorizontalDirection();
        BlockState state = defaultBlockState().setValue(side(look.getClockWise()), true)
                .setValue(side(look.getCounterClockWise()), true);
        return shaped(state, context.getLevel(), context.getClickedPos());
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
            Direction direction, BlockPos neighbourPos, BlockState neighbour, RandomSource random) {
        return shaped(state, level, pos);
    }

    private static BlockState shaped(BlockState state, BlockGetter level, BlockPos pos) {
        boolean anyRoof = false, capNS = false, capEW = false;
        boolean[] roof = new boolean[4], cap = new boolean[4];
        for (Direction d : Direction.Plane.HORIZONTAL) {
            int i = d.get2DDataValue();
            cap[i] = level.getBlockState(pos.relative(d)).getBlock() instanceof RoofTopBlock;
            BlockState below = level.getBlockState(pos.relative(d).below());
            roof[i] = below.getBlock() instanceof StairBlock && below.getValue(StairBlock.HALF) == Half.BOTTOM
                    && below.getValue(StairBlock.FACING) == d.getOpposite();
            anyRoof |= roof[i];
            if (cap[i] && d.getAxis() == Direction.Axis.Z)
                capNS = true;
            else if (cap[i])
                capEW = true;
        }
        if (!anyRoof && !capNS && !capEW)
            return state; // nothing to read: as it was placed
        for (Direction d : Direction.Plane.HORIZONTAL) {
            int i = d.get2DDataValue();
            boolean slopes;
            if (anyRoof)
                slopes = roof[i] && !cap[i];
            else // a ridge along its caps: it falls away to the two sides they are not on
                slopes = capNS != capEW && (d.getAxis() == Direction.Axis.Z ? capEW : capNS);
            state = state.setValue(side(d), slopes);
        }
        return state;
    }

    @Override
    protected boolean useShapeForLightOcclusion(BlockState state) {
        return true;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }
}
