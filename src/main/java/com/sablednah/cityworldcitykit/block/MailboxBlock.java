package com.sablednah.cityworldcitykit.block;

import java.util.EnumMap;
import java.util.Map;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A house's mailbox at the kerb: a box on a post, so two boxes where a {@link ClutterBlock} has one (a player
 * walks past the post, not into the air beside it). Both are given for the piece facing north (its door toward -z)
 * and turned with {@code facing}, as the blockstate turns the model: {@code facing} is the way the door faces. It
 * holds nothing: it is a thing to look at.
 */
public class MailboxBlock extends HorizontalDirectionalBlock {

    private final Map<Direction, VoxelShape> shapes = new EnumMap<>(Direction.class);
    private final double[] post, head;

    /** @param post the post's box and @param head the box on it, each x0, y0, z0, x1, y1, z1 in sixteenths. */
    public MailboxBlock(BlockBehaviour.Properties properties, double[] post, double[] head) {
        super(properties);
        this.post = post.clone();
        this.head = head.clone();
        for (Direction facing : Direction.Plane.HORIZONTAL)
            shapes.put(facing, Shapes.or(turned(facing, this.post), turned(facing, this.head)));
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    private static VoxelShape turned(Direction facing, double[] b) {
        return Turned.box(facing, b[0], b[1], b[2], b[3], b[4], b[5]);
    }

    @Override
    protected MapCodec<? extends HorizontalDirectionalBlock> codec() {
        // the boxes are the registration's, not the state's: a codec can only rebuild the block it was given
        return simpleCodec(p -> new MailboxBlock(p, post, head));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction face = context.getClickedFace();
        return defaultBlockState().setValue(FACING,
                face.getAxis().isHorizontal() ? face : context.getHorizontalDirection().getOpposite());
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes.get(state.getValue(FACING));
    }
}
