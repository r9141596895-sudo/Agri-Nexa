import logging
from typing import Dict, Any, List
from backend.app.schemas.schemas import (
    ProfitabilityInput, ProfitabilityResponse, ScenarioResult, CostBreakdown
)

logger = logging.getLogger("krishi_mitra.profitability")

class ProfitabilityCalculatorService:
    """
    Deterministic agricultural financial calculator for farmers.
    Performs exact, transparent cost-revenue accounting and scenario modeling.
    """

    @staticmethod
    def calculate_total_costs(costs: CostBreakdown) -> float:
        """Sums all direct and indirect farming operational costs."""
        return float(
            costs.seeds +
            costs.land_preparation +
            costs.fertilizers_and_manure +
            costs.crop_protection_and_pesticides +
            costs.irrigation_electricity +
            costs.labor +
            costs.machinery_rent +
            costs.harvesting +
            costs.packaging_and_bags +
            costs.transportation +
            costs.storage_and_market_cess
        )

    def calculate_crop_profitability(self, data: ProfitabilityInput) -> ProfitabilityResponse:
        area = max(0.1, data.farm_area)
        base_yield_total = data.expected_yield_per_acre * area
        price = max(0.1, data.farm_gate_price_per_unit)
        total_costs = self.calculate_total_costs(data.costs)

        # Baseline Calculations
        gross_revenue = base_yield_total * price
        net_return = gross_revenue - total_costs
        break_even_price = (total_costs / base_yield_total) if base_yield_total > 0 else 0.0
        break_even_yield = (total_costs / price) if price > 0 else 0.0
        roi_percentage = ((net_return / total_costs) * 100.0) if total_costs > 0 else 0.0
        cost_per_area = total_costs / area

        # Percentage cost breakdown
        breakdown_percentages: Dict[str, float] = {}
        cost_dict = data.costs.model_dump()
        for k, v in cost_dict.items():
            pct = (v / total_costs * 100.0) if total_costs > 0 else 0.0
            breakdown_percentages[k] = round(pct, 2)

        # Scenarios: Conservative, Expected, Optimistic
        scenarios: List[ScenarioResult] = [
            # Low / Conservative: -15% yield, -10% market price
            self._compute_scenario(
                name="Conservative (Low)",
                yield_amount=round(base_yield_total * 0.85, 2),
                yield_unit=data.yield_unit,
                price=round(price * 0.90, 2),
                total_costs=total_costs
            ),
            # Expected / Modal: Normal estimates
            self._compute_scenario(
                name="Expected (Modal)",
                yield_amount=round(base_yield_total, 2),
                yield_unit=data.yield_unit,
                price=round(price, 2),
                total_costs=total_costs
            ),
            # High / Optimistic: +20% yield with good weather, +15% off-season market peak
            self._compute_scenario(
                name="Optimistic (High)",
                yield_amount=round(base_yield_total * 1.20, 2),
                yield_unit=data.yield_unit,
                price=round(price * 1.15, 2),
                total_costs=total_costs
            ),
        ]

        return ProfitabilityResponse(
            crop_name=data.crop_name,
            farm_area=data.farm_area,
            area_unit=data.area_unit,
            total_cost=round(total_costs, 2),
            cost_per_area_unit=round(cost_per_area, 2),
            gross_revenue=round(gross_revenue, 2),
            net_return=round(net_return, 2),
            break_even_price=round(break_even_price, 2),
            break_even_yield=round(break_even_yield, 2),
            roi_percentage=round(roi_percentage, 2),
            scenarios=scenarios,
            cost_breakdown_percentages=breakdown_percentages,
            disclaimer=(
                "Estimates are calculated using deterministic financial models. "
                "Actual returns depend on local mandi fluctuations, weather conditions, and harvest quality. "
                "Calculations do not represent guaranteed income."
            )
        )

    def _compute_scenario(
        self,
        name: str,
        yield_amount: float,
        yield_unit: str,
        price: float,
        total_costs: float
    ) -> ScenarioResult:
        gross = yield_amount * price
        net = gross - total_costs
        roi = ((net / total_costs) * 100.0) if total_costs > 0 else 0.0
        return ScenarioResult(
            scenario=name,
            yield_amount=round(yield_amount, 2),
            yield_unit=yield_unit,
            price_per_unit=round(price, 2),
            gross_revenue=round(gross, 2),
            total_costs=round(total_costs, 2),
            net_return=round(net, 2),
            roi_percentage=round(roi, 2)
        )

profitability_service = ProfitabilityCalculatorService()
