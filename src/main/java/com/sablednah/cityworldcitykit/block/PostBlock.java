package com.sablednah.cityworldcitykit.block;

// From CityWorld: Cyberpunk (same owner, GPL-3.0-only): only the package and the registry names differ, so a fix
// made there can be carried here by copying the file again.

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A thin metal post: what stands where CityWorld would stand a wooden fence post (a corner column, an aerial). */
public class PostBlock extends Block {

    public static final MapCodec<PostBlock> CODEC = simpleCodec(PostBlock::new);
    private static final VoxelShape SHAPE = Block.box(6, 0, 6, 10, 16, 10);

    public PostBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }
}
