package com.sablednah.cityworldcitykit.block;

import java.util.HashMap;
import java.util.Map;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A staircase's banister, in the cell BESIDE the stair it guards: a handrail on balusters rising toward
 * {@code facing} (the way the stair climbs), along one edge of its own cell. {@code toggle} true puts it on the
 * LEFT edge looking the way it faces, false on the right: the edge it shares with the stair. That is the meaning
 * CityWorld's house stairs give the two properties (Plugins/StructureOnGroundProvider.drawStairRun), which finds
 * this block by name from the stair it stands beside ({@code <wood>_<style>_stairs} to
 * {@code <wood>_<style>_railing}).
 */
public class BanisterBlock extends HorizontalDirectionalBlock {

    public static final MapCodec<BanisterBlock> CODEC = simpleCodec(BanisterBlock::new);
    public static final BooleanProperty TOGGLE = BooleanProperty.create("toggle");

    private final Map<BlockState, VoxelShape> shapes = new HashMap<>();

    public BanisterBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(TOGGLE, false));
        for (BlockState state : stateDefinition.getPossibleStates())
            shapes.put(state, rail(state.getValue(FACING), state.getValue(TOGGLE)));
    }

    /**
     * The rail along the left or the right edge of a cell whose stair climbs toward {@code facing}: a block and a
     * half high over the low tread, two blocks over the high one.
     */
    static VoxelShape rail(Direction facing, boolean left) {
        double x0 = left ? 0 : 14, x1 = x0 + 2;
        return Shapes.or(Turned.box(facing, x0, 0, 8, x1, 24, 16), Turned.box(facing, x0, 0, 0, x1, 32, 8));
    }

    @Override
    protected MapCodec<? extends HorizontalDirectionalBlock> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, TOGGLE);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // rising away from whoever places it, on the edge of the cell nearer where they clicked
        Direction facing = context.getHorizontalDirection(), left = facing.getCounterClockWise();
        BlockPos pos = context.getClickedPos();
        double across = (context.getClickLocation().x - pos.getX() - 0.5) * left.getStepX()
                + (context.getClickLocation().z - pos.getZ() - 0.5) * left.getStepZ();
        return defaultBlockState().setValue(FACING, facing).setValue(TOGGLE, across > 0);
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return mirror == Mirror.NONE ? state
                : state.setValue(FACING, mirror.mirror(state.getValue(FACING))).cycle(TOGGLE);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.get(state);
    }
}
