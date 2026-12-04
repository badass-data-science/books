"""
Python model 'quantified-supply-chain.py'
Translated using PySD
"""

from pathlib import Path
import numpy as np

from pysd.py_backend.statefuls import NonNegativeInteg
from pysd import Component

__pysd_version__ = "3.14.3"

__data = {"scope": None, "time": lambda: 0}

_root = Path(__file__).parent


component = Component()

#######################################################################
#                          CONTROL VARIABLES                          #
#######################################################################

_control_vars = {
    "initial_time": lambda: 0,
    "final_time": lambda: 8,
    "time_step": lambda: 1,
    "saveper": lambda: time_step(),
}


def _init_outer_references(data):
    for key in data:
        __data[key] = data[key]


@component.add(name="Time")
def time():
    """
    Current time of the model.
    """
    return __data["time"]()


@component.add(
    name="INITIAL TIME", units="Weeks", comp_type="Constant", comp_subtype="Normal"
)
def initial_time():
    """
    The initial time for the simulation.
    """
    return __data["time"].initial_time()


@component.add(
    name="FINAL TIME", units="Weeks", comp_type="Constant", comp_subtype="Normal"
)
def final_time():
    """
    The final time for the simulation.
    """
    return __data["time"].final_time()


@component.add(
    name="TIME STEP", units="Weeks", comp_type="Constant", comp_subtype="Normal"
)
def time_step():
    """
    The time step for the simulation.
    """
    return __data["time"].time_step()


@component.add(
    name="SAVEPER",
    units="Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"time_step": 1},
)
def saveper():
    """
    The save time step for the simulation.
    """
    return __data["time"].saveper()


#######################################################################
#                           MODEL VARIABLES                           #
#######################################################################


@component.add(
    name="Scheduled Output",
    units="tons/Weeks",
    comp_type="Constant",
    comp_subtype="Normal",
)
def scheduled_output():
    """
    PLACEHOLDER: the assembly deadlines' required pace (Ch. 1's deadlines). Set equal to the henchman-hours cap, so this quarter's schedule has zero slack: the stockpile keeps pace exactly, and any shortfall at all opens a gap.
    """
    return 60


@component.add(
    name="Scheduled Stockpile",
    units="tons",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"scheduled_output": 1, "time": 1},
)
def scheduled_stockpile():
    """
    What the deadlines say the stockpile should hold by now.
    """
    return scheduled_output() * time()


@component.add(
    name="Stockpile Shortfall",
    units="tons",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"scheduled_stockpile": 1, "warhead_stockpile": 1},
)
def stockpile_shortfall():
    """
    How far the stockpile is behind schedule; zero when on or ahead of it.
    """
    return float(np.maximum(0, scheduled_stockpile() - warhead_stockpile()))


@component.add(
    name="Shortfall For Full Urgency",
    units="tons",
    comp_type="Constant",
    comp_subtype="Normal",
)
def shortfall_for_full_urgency():
    """
    PLACEHOLDER: a shortfall of one week's scheduled output makes every order a rush order.
    """
    return 60


@component.add(
    name="Ore Order Urgency",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"stockpile_shortfall": 1, "shortfall_for_full_urgency": 1},
)
def ore_order_urgency():
    """
    Ch. 10's "ore-order urgency": 0 (no rush) to 1 (every order rushed), rising with the shortfall. Stockpile -> urgency is the CLD's minus link.
    """
    return float(np.minimum(1, stockpile_shortfall() / shortfall_for_full_urgency()))


@component.add(
    name="Corner Cutting",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"rushed_ore_in_transit": 1, "ore_in_transit": 1},
)
def corner_cutting():
    """
    Ch. 10's "corner-cutting": the share of ore reaching the refinery that was rushed, on which the refinery cuts corners. Read off the co-flow, so it lags urgency by the transit time.
    """
    return rushed_ore_in_transit() / float(np.maximum(ore_in_transit(), 1))


@component.add(
    name="Quality Loss From Corner Cutting",
    units="dmnl",
    comp_type="Constant",
    comp_subtype="Normal",
)
def quality_loss_from_corner_cutting():
    """
    PLACEHOLDER: refining an all-rushed batch halves its quality.
    """
    return 0.5


@component.add(
    name="Refined Villainium Quality",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"quality_loss_from_corner_cutting": 1, "corner_cutting": 1},
)
def refined_villainium_quality():
    """
    Ch. 10's "refined villainium quality", 1 = full spec. A simplification: it treats each week's refining as what assembly uses that week; a fuller model would carry quality as a co-flow beside Refined Villainium On Hand.
    """
    return 1 - quality_loss_from_corner_cutting() * corner_cutting()


@component.add(
    name="Assembly Defect Rate",
    units="dmnl",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"refined_villainium_quality": 1},
)
def assembly_defect_rate():
    """
    Ch. 10's "assembly defect rate": PLACEHOLDER, defects in proportion to lost quality; zero at full spec, matching Ch. 16's table (every assembled ton reaches the stockpile).
    """
    return 1 - refined_villainium_quality()


@component.add(
    name="Effective Stockpile Growth",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"assembly_rate": 1, "defect_scrap": 1},
)
def effective_stockpile_growth():
    """
    Ch. 10's "effective stockpile growth": the stockpile's net flow, assembly in minus scrap out. Reported, not used by any equation; the stock integrates its two flows directly.
    """
    return assembly_rate() - defect_scrap()


@component.add(
    name="Ore Delivered",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ore_in_transit": 1, "transit_time": 1, "refinery_capacity": 1},
)
def ore_delivered():
    """
    Ore reaching the refinery each week: what's in transit, released over the transit time, never more than the refinery can take (Ch. 16's min(ore_available, refinery_capacity)).
    """
    return float(np.minimum(ore_in_transit() / transit_time(), refinery_capacity()))


@component.add(
    name="Transit Time", units="Weeks", comp_type="Constant", comp_subtype="Normal"
)
def transit_time():
    """
    Figure 16.1: a 2-week transit delay.
    """
    return 2


@component.add(
    name="Refinery Capacity",
    units="tons/Weeks",
    comp_type="Constant",
    comp_subtype="Normal",
)
def refinery_capacity():
    """
    Ch. 16: 100 tons/week.
    """
    return 100


@component.add(
    name="Refining Yield", units="dmnl", comp_type="Constant", comp_subtype="Normal"
)
def refining_yield():
    """
    Ch. 16: 90% conversion yield. An honest guess, not a measured fact (Ch. 16).
    """
    return 0.9


@component.add(
    name="Henchman Hours Capacity",
    units="tons/Weeks",
    comp_type="Constant",
    comp_subtype="Normal",
)
def henchman_hours_capacity():
    """
    Ch. 16: assembly is capped at 60 tons/week by henchman-hours, downstream of the Bureau of Villainous Workplace Standards' rest-break mandate.
    """
    return 60


@component.add(
    name="Mining Rate", units="tons/Weeks", comp_type="Constant", comp_subtype="Normal"
)
def mining_rate():
    """
    PLACEHOLDER: set equal to Ch. 16's steady 90 tons/week of arriving ore, so the transit pipeline neither fills nor drains this quarter.
    """
    return float(np.maximum(90, 0))


@component.add(
    name="Refining Rate",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ore_delivered": 1, "refining_yield": 1},
)
def refining_rate():
    """
    Ch. 16: refining_rate = min(ore_available, refinery_capacity) x yield = min(90, 100) x 0.9 = 81 tons/week.
    """
    return float(np.maximum(ore_delivered() * refining_yield(), 0))


@component.add(
    name="Refining Losses",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ore_delivered": 1, "refining_yield": 1},
)
def refining_losses():
    """
    The 10% of delivered ore that refining doesn't recover, leaving the boundary as slag. Implied by Ch. 16's 90% yield; a separate drain because a pipe conserves what it carries.
    """
    return float(np.maximum(ore_delivered() * (1 - refining_yield()), 0))


@component.add(
    name="Assembly Rate",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "refined_villainium_on_hand": 1,
        "refining_rate": 1,
        "time_step": 2,
        "henchman_hours_capacity": 1,
    },
)
def assembly_rate():
    """
    Ch. 16: assembly_rate = min(refined_villainium_available, henchman_hours_capacity). "Available" includes this week's refining output, matching Ch. 16's hand-worked table (week 1: min(50 + 81, 60) = 60).
    """
    return float(
        np.maximum(
            float(
                np.minimum(
                    (refined_villainium_on_hand() + refining_rate() * time_step())
                    / time_step(),
                    henchman_hours_capacity(),
                )
            ),
            0,
        )
    )


@component.add(
    name="Rushed Ore Shipped",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"mining_rate": 1, "ore_order_urgency": 1},
)
def rushed_ore_shipped():
    """
    Ore shipped under urgency: the week's mining, times how urgent the order was. Rushing changes how ore is handled, not how much is mined.
    """
    return float(np.maximum(mining_rate() * ore_order_urgency(), 0))


@component.add(
    name="Rushed Ore Delivered",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"ore_delivered": 1, "corner_cutting": 1},
)
def rushed_ore_delivered():
    """
    Rushed ore reaching the refinery: its share of each week's deliveries.
    """
    return float(np.maximum(ore_delivered() * corner_cutting(), 0))


@component.add(
    name="Defect Scrap",
    units="tons/Weeks",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"assembly_rate": 1, "assembly_defect_rate": 1},
)
def defect_scrap():
    """
    Assembled warheads that fail inspection and are scrapped, leaving the stockpile (to a sink). Effective stockpile growth is the stockpile's net flow: Assembly Rate in, minus this.
    """
    return float(np.maximum(assembly_rate() * assembly_defect_rate(), 0))


@component.add(
    name="Ore In Ground",
    units="tons",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_ore_in_ground": 1},
    other_deps={"_integ_ore_in_ground": {"initial": {}, "step": {"mining_rate": 1}}},
)
def ore_in_ground():
    """
    Unmined villainium ore ("large, slow-depleting" in Figure 16.1). PLACEHOLDER initial value: the book never sizes the deposit.
    """
    return _integ_ore_in_ground()


_integ_ore_in_ground = NonNegativeInteg(
    lambda: -mining_rate(), lambda: 10000, "_integ_ore_in_ground"
)


@component.add(
    name="Ore In Transit",
    units="tons",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_ore_in_transit": 1},
    other_deps={
        "_integ_ore_in_transit": {
            "initial": {"mining_rate": 1, "transit_time": 1},
            "step": {"mining_rate": 1, "refining_rate": 1, "refining_losses": 1},
        }
    },
)
def ore_in_transit():
    """
    Mined ore on its way to the refinery: the shipping stage. Starts at the steady state for the transit delay, mining rate x transit time (180 tons at Figure 16.1's 2 weeks and 90 tons/week), so deliveries hold at Ch. 16's steady 90 tons/week; written as an equation so it stays at steady state when Ch. 18's sensitivity analysis varies the transit time.
    """
    return _integ_ore_in_transit()


_integ_ore_in_transit = NonNegativeInteg(
    lambda: mining_rate() - refining_rate() - refining_losses(),
    lambda: mining_rate() * transit_time(),
    "_integ_ore_in_transit",
)


@component.add(
    name="Refined Villainium On Hand",
    units="tons",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_refined_villainium_on_hand": 1},
    other_deps={
        "_integ_refined_villainium_on_hand": {
            "initial": {},
            "step": {"refining_rate": 1, "assembly_rate": 1},
        }
    },
)
def refined_villainium_on_hand():
    """
    Refined villainium in the warehouse. Initial 50 tons (Ch. 16).
    """
    return _integ_refined_villainium_on_hand()


_integ_refined_villainium_on_hand = NonNegativeInteg(
    lambda: refining_rate() - assembly_rate(),
    lambda: 50,
    "_integ_refined_villainium_on_hand",
)


@component.add(
    name="Warhead Stockpile",
    units="tons",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_warhead_stockpile": 1},
    other_deps={
        "_integ_warhead_stockpile": {
            "initial": {},
            "step": {"assembly_rate": 1, "defect_scrap": 1},
        }
    },
)
def warhead_stockpile():
    """
    Assembled warheads, in tons of refined villainium assembled (Ch. 9, 16, and 17 all call this the warhead stockpile).
    """
    return _integ_warhead_stockpile()


_integ_warhead_stockpile = NonNegativeInteg(
    lambda: assembly_rate() - defect_scrap(), lambda: 0, "_integ_warhead_stockpile"
)


@component.add(
    name="Rushed Ore In Transit",
    units="tons",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_rushed_ore_in_transit": 1},
    other_deps={
        "_integ_rushed_ore_in_transit": {
            "initial": {},
            "step": {"rushed_ore_shipped": 1, "rushed_ore_delivered": 1},
        }
    },
)
def rushed_ore_in_transit():
    """
    Chapter 10's loop, translated (Ch. 16): the share of Ore In Transit that was ordered under urgency, tracked as a co-flow beside it. This stock IS the CLD's delay mark on ore-order urgency -> corner-cutting: rushed ore enters it when it's shipped and leaves when it reaches the refinery, about the transit time later. Starts empty: no order this quarter was rushed.
    """
    return _integ_rushed_ore_in_transit()


_integ_rushed_ore_in_transit = NonNegativeInteg(
    lambda: rushed_ore_shipped() - rushed_ore_delivered(),
    lambda: 0,
    "_integ_rushed_ore_in_transit",
)
