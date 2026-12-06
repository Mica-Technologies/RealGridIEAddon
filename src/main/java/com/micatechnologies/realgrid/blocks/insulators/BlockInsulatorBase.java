package com.micatechnologies.realgrid.blocks.insulators;

import blusunrize.immersiveengineering.api.IEProperties;
import blusunrize.immersiveengineering.api.energy.wires.TileEntityImmersiveConnectable;
import com.micatechnologies.realgrid.RealGrid;
import com.micatechnologies.realgrid.blocks.bankmounts.BlockTransformerBankMount;
import com.micatechnologies.realgrid.blocks.crossarms.ArmSeat;
import com.micatechnologies.realgrid.blocks.cutoffs.BlockCutoffSwitchBase;
import com.micatechnologies.realgrid.blocks.lightmounts.BlockPoleLightMount;
import com.micatechnologies.realgrid.blocks.lightmounts.BlockPoleLightMountTip;
import com.micatechnologies.realgrid.init.IRealGridTileEntityProvider;
import com.micatechnologies.realgrid.init.RealGridRegistry;
import net.minecraft.block.Block;
import net.minecraft.block.ITileEntityProvider;
import net.minecraft.block.material.Material;
import net.minecraft.block.properties.IProperty;
import net.minecraft.block.properties.PropertyDirection;
import net.minecraft.block.properties.PropertyEnum;
import net.minecraft.block.state.BlockStateContainer;
import net.minecraft.block.state.IBlockState;
import net.minecraft.creativetab.CreativeTabs;
import net.minecraft.entity.EntityLivingBase;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.tileentity.TileEntity;
import net.minecraft.util.BlockRenderLayer;
import net.minecraft.util.EnumBlockRenderType;
import net.minecraft.util.EnumFacing;
import net.minecraft.util.EnumHand;
import net.minecraft.util.NonNullList;
import net.minecraft.util.math.AxisAlignedBB;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.IBlockAccess;
import net.minecraft.world.World;
import net.minecraftforge.common.property.ExtendedBlockState;
import net.minecraftforge.common.property.IExtendedBlockState;
import net.minecraftforge.common.property.IUnlistedProperty;

import javax.annotation.Nullable;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.HashSet;
import java.util.Set;

/**
 * Abstract base block for all insulator variants.
 * Single block, directional, with associated TileEntity.
 */
public abstract class BlockInsulatorBase extends Block implements ITileEntityProvider,
    IRealGridTileEntityProvider
{
    public static final PropertyDirection FACING = PropertyDirection.create("facing", EnumFacing.Plane.HORIZONTAL);

    /**
     * Where a top-mounted insulator sits: on its own, or on the crossarm below it, moved back towards
     * the pole (see {@link InsulatorSeat}). Worked out from the block below, never stored. Only the
     * top-mounted insulators have it; side-mounted and dead-end ones reach out from a pole instead.
     */
    public static final PropertyEnum<InsulatorSeat> SEAT = PropertyEnum.create("seat", InsulatorSeat.class);

    /**
     * Where a side-mounted or dead-end insulator hangs off a crossarm behind it (see {@link ArmSeat}).
     * Worked out from the block behind, never stored. Only the direction-dependent insulators have it.
     */
    public static final PropertyEnum<ArmSeat> ARM = PropertyEnum.create("arm", ArmSeat.class);

    protected static final AxisAlignedBB DEFAULT_AABB = new AxisAlignedBB(0.25, 0.0, 0.25, 0.75, 0.875, 0.75);

    public BlockInsulatorBase(String registryName)
    {
        super(Material.ROCK);
        setRegistryName(RealGrid.MODID, registryName);
        setTranslationKey(RealGrid.MODID + "." + registryName);
        setHardness(1.5f);
        setResistance(10.0f);
        setDefaultState(blockState.getBaseState().withProperty(FACING, EnumFacing.NORTH));
        RealGridRegistry.registerBlock(this);
    }

    // -----------------------------------------------------------------------
    // IRealGridTileEntityProvider
    // -----------------------------------------------------------------------

    @Override
    public String getTileEntityName()
    {
        return getRegistryName().getPath();
    }

    @Override
    public Class<? extends TileEntity> getTileEntityClass()
    {
        return createNewTileEntity(null, 0).getClass();
    }

    // Only expose meta=0 (FACING=NORTH) in creative/JEI to prevent duplicate entries.
    @Override
    public void getSubBlocks(CreativeTabs tab, NonNullList<ItemStack> items)
    {
        items.add(new ItemStack(Item.getItemFromBlock(this), 1, 0));
    }

    @Override
    protected BlockStateContainer createBlockState()
    {
        IProperty[] properties = isTopMount() ? new IProperty[]{FACING, SEAT} : new IProperty[]{FACING, ARM};
        return new ExtendedBlockState(this, properties,
            new IUnlistedProperty[]{IEProperties.CONNECTIONS, IEProperties.TILEENTITY_PASSTHROUGH});
    }

    /**
     * @return whether this insulator stands on the block below it, from its tile entity's geometry.
     *         Called while the block is being constructed, so it relies only on
     *         {@link #createNewTileEntity}, which every variant implements without needing a world.
     */
    public boolean isTopMount()
    {
        if (topMount == null)
        {
            TileEntity te = createNewTileEntity(null, 0);
            topMount = te instanceof TileEntityInsulatorBase && ((TileEntityInsulatorBase) te).geometry.isTopMount();
        }
        return topMount;
    }

    /** Whether this is a top-mounted insulator; worked out once, on first asking. */
    private Boolean topMount;

    @Override
    public IBlockState getActualState(IBlockState state, IBlockAccess world, BlockPos pos)
    {
        if (state.getPropertyKeys().contains(SEAT))
            return state.withProperty(SEAT, InsulatorSeat.at(world, pos));
        if (state.getPropertyKeys().contains(ARM))
            return state.withProperty(ARM, ArmSeat.of(world, pos, state.getValue(FACING)));
        return state;
    }

    @Override
    public IBlockState getExtendedState(IBlockState state, IBlockAccess world, BlockPos pos)
    {
        if (state instanceof IExtendedBlockState)
        {
            TileEntity te = world.getTileEntity(pos);
            if (te instanceof TileEntityImmersiveConnectable)
            {
                state = ((IExtendedBlockState) state)
                    .withProperty(IEProperties.CONNECTIONS,
                        ((TileEntityImmersiveConnectable) te).genConnBlockstate())
                    .withProperty(IEProperties.TILEENTITY_PASSTHROUGH, te);
            }
        }
        return state;
    }

    @Override
    public boolean canRenderInLayer(IBlockState state, BlockRenderLayer layer)
    {
        return layer == BlockRenderLayer.SOLID || layer == BlockRenderLayer.TRANSLUCENT;
    }

    @Override
    public IBlockState getStateFromMeta(int meta)
    {
        EnumFacing facing = EnumFacing.byHorizontalIndex(meta & 3);
        return getDefaultState().withProperty(FACING, facing);
    }

    @Override
    public int getMetaFromState(IBlockState state)
    {
        return state.getValue(FACING).getHorizontalIndex();
    }

    @Override
    public IBlockState getStateForPlacement(World world, BlockPos pos, EnumFacing facing,
                                            float hitX, float hitY, float hitZ,
                                            int meta, EntityLivingBase placer, EnumHand hand)
    {
        EnumFacing playerFacing = placer.getHorizontalFacing().getOpposite();
        return getDefaultState().withProperty(FACING, playerFacing);
    }

    @Override
    public void onBlockPlacedBy(World world, BlockPos pos, IBlockState state,
                                EntityLivingBase placer, ItemStack stack)
    {
        if (!world.isRemote)
        {
            EnumFacing facing = state.getValue(FACING);
            TileEntity te = world.getTileEntity(pos);
            if (te instanceof TileEntityInsulatorBase)
            {
                ((TileEntityInsulatorBase) te).facing = facing;
            }
        }
    }

    /**
     * Drops the insulator once nothing is left holding it up. Without this an insulator whose pole was
     * mined stayed floating in the air, keeping its wires with it.
     *
     * <p>The test is deliberately weak: any solid neighbour on any of the six sides counts. Insulators
     * do not record which side they mount to, and the variants differ -- the top-mount presets rest on
     * the block below while the side-mount and dead-end ones reach out from a pole beside them -- so a
     * rule that named one required side would have to guess it. Guessing wrongly would drop every
     * insulator already built on that guess the moment a neighbour updated. This catches the case the
     * issue describes, an insulator left hanging in mid air, and leaves anything still touching a block
     * alone.
     *
     * <p>Hung hardware does not hold itself up (see {@link #hasAnySupport}): a group of insulators
     * touching only each other once their pole is gone drops, one after another, as each removal
     * updates the next.
     */
    @Override
    public void neighborChanged(IBlockState state, World world, BlockPos pos, Block block, BlockPos fromPos)
    {
        super.neighborChanged(state, world, pos, block, fromPos);
        if (world.isRemote || hasAnySupport(world, pos))
            return;

        // breakBlock runs from setBlockToAir and drops the attached wires as coils.
        dropBlockAsItem(world, pos, state, 0);
        world.setBlockToAir(pos);
    }

    /** How many touching pieces of hung hardware to search before assuming the group is held up. */
    private static final int MAX_GROUP = 256;

    /**
     * @return whether the block is hardware that hangs off something rather than holding anything up:
     *         insulators, cutoff switches, pole light mounts (and their tips) and transformer bank mount
     *         frames. Their materials are solid, so without this a group of them touching each other
     *         held itself up in mid air once the pole under it was gone.
     */
    public static boolean isHungHardware(Block block)
    {
        return block instanceof BlockInsulatorBase
            || block instanceof BlockCutoffSwitchBase
            || block instanceof BlockPoleLightMount
            || block instanceof BlockPoleLightMountTip
            || block instanceof BlockTransformerBankMount;
    }

    /**
     * @return true if the hung hardware at {@code pos}, or any hung hardware touching it through an
     *         unbroken chain of hung hardware, has a solid neighbour that is not itself hung hardware
     *         (a pole, a crossarm, the ground). A group too large to search is taken as held up, so a
     *         big build is never dropped by mistake.
     */
    public static boolean hasAnySupport(World world, BlockPos pos)
    {
        Set<BlockPos> seen = new HashSet<>();
        Deque<BlockPos> todo = new ArrayDeque<>();
        seen.add(pos);
        todo.add(pos);
        while (!todo.isEmpty())
        {
            if (seen.size() > MAX_GROUP)
                return true;
            BlockPos at = todo.poll();
            for (EnumFacing side : EnumFacing.VALUES)
            {
                BlockPos next = at.offset(side);
                if (seen.contains(next) || !world.isBlockLoaded(next))
                    continue;
                IBlockState neighbour = world.getBlockState(next);
                if (isHungHardware(neighbour.getBlock()))
                {
                    seen.add(next);
                    todo.add(next);
                }
                else if (neighbour.getMaterial().isSolid())
                    return true;
            }
        }
        return false;
    }

    @Override
    public void breakBlock(World world, BlockPos pos, IBlockState state)
    {
        if (!world.isRemote)
        {
            TileEntity te = world.getTileEntity(pos);
            if (te instanceof TileEntityInsulatorBase)
            {
                ((TileEntityInsulatorBase) te).onBlockDestroyed();
            }
        }
        super.breakBlock(world, pos, state);
    }

    @Override
    public AxisAlignedBB getBoundingBox(IBlockState state, IBlockAccess source, BlockPos pos)
    {
        TileEntity te = source.getTileEntity(pos);
        if (te instanceof TileEntityInsulatorBase)
        {
            float[] bounds = ((TileEntityInsulatorBase) te).getBlockBounds();
            if (bounds != null)
            {
                return new AxisAlignedBB(bounds[0], bounds[1], bounds[2], bounds[3], bounds[4], bounds[5]);
            }
        }
        return DEFAULT_AABB;
    }

    @Override
    public boolean isOpaqueCube(IBlockState state) { return false; }

    @Override
    public boolean isFullCube(IBlockState state) { return false; }

    @Override
    public EnumBlockRenderType getRenderType(IBlockState state) { return EnumBlockRenderType.MODEL; }

    @Override
    public boolean eventReceived(IBlockState state, World world, BlockPos pos, int id, int param)
    {
        TileEntity te = world.getTileEntity(pos);
        return te != null && te.receiveClientEvent(id, param);
    }

    @Override
    public boolean hasTileEntity(IBlockState state) { return true; }

    @Nullable
    @Override
    public abstract TileEntity createNewTileEntity(World world, int meta);
}
