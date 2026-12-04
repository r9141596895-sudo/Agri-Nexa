import pytest
from backend.app.services.profitability_service import profitability_service
from backend.app.schemas.schemas import ProfitabilityInput, CostBreakdown

def test_profitability_calculation_deterministic():
    costs = CostBreakdown(
        seeds=2000.0,
        land_preparation=3000.0,
        fertilizers_and_manure=4000.0,
        crop_protection_and_pesticides=1000.0,
        irrigation_electricity=1500.0,
        labor=5000.0,
        machinery_rent=2500.0,
        harvesting=3000.0,
        packaging_and_bags=500.0,
        transportation=1500.0,
        storage_and_market_cess=500.0
    )

    data = ProfitabilityInput(
        crop_name="Finger Millet (Ragi)",
        farm_area=2.0,
        area_unit="Acres",
        expected_yield_per_acre=18.0,  # 36 quintals total
        yield_unit="Quintals",
        farm_gate_price_per_unit=3800.0,
        costs=costs
    )

    result = profitability_service.calculate_crop_profitability(data)

    # Expected Total Costs: 2000+3000+4000+1000+1500+5000+2500+3000+500+1500+500 = 24,500
    assert result.total_cost == 24500.0
    assert result.cost_per_area_unit == 12250.0  # 24500 / 2 acres

    # Expected Gross Revenue = 36 quintals * 3800 = 136,800
    assert result.gross_revenue == 136800.0

    # Net Return = 136800 - 24500 = 112,300
    assert result.net_return == 112300.0

    # Break-even Price = 24500 / 36 = ~680.56 Rs/quintal
    assert round(result.break_even_price, 2) == 680.56

    # Break-even Yield = 24500 / 3800 = ~6.45 quintals
    assert round(result.break_even_yield, 2) == 6.45

    # Check scenarios (3 scenarios: low, expected, optimistic)
    assert len(result.scenarios) == 3
    low = result.scenarios[0]
    expected = result.scenarios[1]
    high = result.scenarios[2]

    assert low.gross_revenue < expected.gross_revenue < high.gross_revenue
    assert low.net_return < expected.net_return < high.net_return
