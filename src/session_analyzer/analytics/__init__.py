"""Analytics modules: bout decomposition, matching-law fitting, choice
allocation, response latency, progressive-ratio breakpoint detection,
delay and probability discounting, demand-curve fitting, single-alternative hyperbola,
resistance-to-change (behavioral momentum), and aversive control
(free-operant avoidance and punishment)."""

from .aversive import (
    AvoidanceMetrics,
    PunishmentMetrics,
    analyze_avoidance,
    analyze_punishment,
)
from .bout import BoutMetrics, analyze_bouts
from .breakpoint import (
    BreakpointResult,
    IRTBreakpointResult,
    IRTBreakpointStatus,
    PauseBreakpointResult,
    detect_breakpoint,
    detect_pause_breakpoint,
    estimate_irt_breakpoint,
)
from .change_point import (
    AcquisitionSummary,
    ChangePointResult,
    acquisition_summary,
    change_points,
    change_points_from_times,
)
from .choice import (
    ChoiceAllocation,
    ChoiceMode,
    ExclusiveChoiceResult,
    classify_choice_mode,
    compute_choice_allocation,
    detect_exclusive_choice,
)
from .clock_drift import ClockDriftResult, analyze_clock_drift, clock_drift_from_okl
from .concurrent_chains import (
    ConcurrentChainsPrediction,
    predict_concurrent_chains_choice,
)
from .cross_elasticity_matrix import (
    CrossElasticityMatrix,
    compute_cross_elasticity_matrix,
)
from .ddm import EZDiffusionParameters, fit_ez_diffusion
from .extinction_burst import ExtinctionBurstResult, detect_extinction_burst
from .hierarchical_gml import HierarchicalGMLFit, fit_hierarchical_gml
from .hmm_segment import GaussianHMMFit, HMMSegment, fit_gaussian_hmm
from .irt_spectrum import (
    IRTAutocorrelation,
    IRTSpectrum,
    compute_irt_autocorrelation,
    compute_irt_spectrum,
)
from .killeen_law import KilleenLawParameters, fit_killeen_law
from .ngram_entropy import (
    BlockEntropy,
    ConditionalEntropy,
    MarkovOrderEstimate,
    compute_block_entropy,
    compute_conditional_entropy,
    estimate_markov_order,
)
from .psychometric import PsychometricFit, fit_psychometric
from .rescorla_wagner import (
    CompoundRescorlaWagner,
    CompoundTrace,
    CompoundTrial,
    CompoundTrialRecord,
    RescorlaWagnerParameters,
    fit_rescorla_wagner,
    simulate_compound_rescorla_wagner,
    simulate_rescorla_wagner,
)
from .scalar_timing import (
    ScalarPropertyTest,
    ScalarTimingResult,
    analyze_scalar_timing,
    assess_scalar_property,
)
from .schneider_segment import SchneiderTwoStateResult, schneider_two_state
from .stay_switch import (
    CODComplianceResult,
    StaySwitchMetrics,
    analyze_stay_switch,
    check_cod_compliance,
)
from .td_learning import TDLearningTrace, simulate_td_zero
from .delay_reduction import (
    DelayReductionPrediction,
    expected_time_to_reinforcement,
    predict_delay_reduction_choice,
)
from .demand import DemandParameters, fit_exponential_demand
from .discounting import (
    HyperbolicDiscountingParameters,
    HyperbolicProbabilityDiscountingParameters,
    HyperboloidDiscountingParameters,
    NonsystematicDiscountingCheck,
    check_nonsystematic_discounting,
    fit_hyperbolic_discounting,
    fit_hyperbolic_probability_discounting,
    fit_hyperboloid_discounting,
)
from .forgetting import (
    ForgettingFit,
    ForgettingFunction,
    RetentionIntervalPoint,
    analyze_forgetting,
    fit_forgetting_function,
)
from .discontinuous_recording import IntervalRecord, record_intervals
from .generalization import (
    ExponentialGradientParameters,
    GaussianGradientParameters,
    fit_exponential_gradient,
    fit_gaussian_gradient,
)
from .indifference import IndifferencePoint, estimate_indifference_point
from .interobserver_agreement import (
    cohens_kappa,
    exact_count_agreement,
    interval_agreement,
    nonoccurrence_agreement,
    occurrence_agreement,
    total_count_agreement,
)
from .lag_variability import (
    LagVariabilityMetrics,
    analyze_lag_variability,
    compute_lag_pass_rate,
)
from .latency import LatencyMetrics, analyze_latencies, compute_latencies
from .log_survivor import (
    LogSurvivorBilinearFit,
    LogSurvivorCurve,
    compute_log_survivor,
    fit_bilinear_log_survivor,
)
from .laws_of_covariance import (
    LawsOfCovariancePrediction,
    predict_resurgence_laws_of_covariance,
)
from .matching import (
    MatchingParameters,
    SingleAlternativeMatchingParameters,
    estimate_matching_parameters,
    estimate_single_observation_gml,
    fit_single_alternative_matching,
)
from .matching_induction import (
    MatchingInductionParameters,
    fit_matching_with_induction,
    predict_log_ratio_with_induction,
)
from .monetary_choice import (
    MonetaryChoiceItem,
    MonetaryChoiceLadderScore,
    MonetaryChoiceScore,
    indifference_k,
    score_monetary_choice,
)
from .momentum import MomentumParameters, estimate_resistance_to_change
from .observing import (
    ConditionedReinforcementStrength,
    ObservingMetrics,
    compute_conditioned_reinforcement_strength,
    compute_observing_metrics,
)
from .peak import (
    PeakRateFunctionMetrics,
    PeakTrialBinnedMetrics,
    PeakTrialLHLMetrics,
    PeakTrialMLEMetrics,
    analyze_peak_rate_function,
    analyze_peak_trial_binned,
    analyze_peak_trial_lhl,
    analyze_peak_trial_mle,
)
from .pr_schedule import (
    PRClassification,
    StepType,
    classify_pr_schedule,
    extract_step_ratios,
)
from .preference_pulse import (
    PreferencePulse,
    PulsePoint,
    compute_preference_pulse,
    preference_pulse_from_records,
)
from .prp import PRPMetrics, analyze_prps, compute_prps, compute_quarter_life
from .randomization_test import (
    RandomizationTest,
    alternating_randomization_test,
    multiple_baseline_randomization_test,
    phase_randomization_test,
)
from .renewal import (
    PhaseSummary,
    RenewalMetrics,
    analyze_renewal,
    classify_renewal_design,
)
from .resurgence import ResurgenceMetrics, analyze_resurgence
from .reversal_learning import (
    ReversalMetrics,
    ReversalPhase,
    WinStayLoseShift,
    analyze_reversals,
    analyze_win_stay_lose_shift,
)
from .run_length import RunMetrics, analyze_fr_runs
from .signal_detection import (
    ROCCurve,
    SignalDetectionMetrics,
    compute_roc,
    compute_sdt,
)
from .single_case import (
    NonOverlapResult,
    SingleCaseSeries,
    TauURow,
    TauUTable,
    nap,
    nonoverlap,
    pnd,
    select_phases,
    tau,
    tau_u,
    tau_u_table,
)
from .visual_analysis import (
    PhaseContrast,
    PhaseDescriptives,
    VisualAnalysis,
    contrast_phases,
    describe_phases,
    visual_analysis,
)
from .stimulus_control import (
    DiscriminationRatio,
    PeakShiftResult,
    compute_discrimination_ratio,
    detect_peak_shift,
)
from .survival import SurvivalCurve, kaplan_meier
from .time_matching import (
    TimeMatchingParameters,
    estimate_time_matching_parameters,
)
from .tracking import TrackingIndex, TrackingType, compute_tracking_index
from .unit_price import (
    CrossPriceElasticity,
    UnitPriceElasticity,
    compute_cross_price_elasticity,
    compute_unit_prices,
    fit_unit_price_elasticity,
)
from .variability import VariabilityMetrics, compute_u_value
from .within_session import (
    WithinSessionDynamics,
    analyze_within_session,
    bin_response_rates,
)

__all__ = [
    "AcquisitionSummary",
    "ChangePointResult",
    "acquisition_summary",
    "change_points",
    "change_points_from_times",
    "AvoidanceMetrics",
    "BlockEntropy",
    "BoutMetrics",
    "BreakpointResult",
    "CODComplianceResult",
    "ChoiceAllocation",
    "ChoiceMode",
    "ClockDriftResult",
    "ConcurrentChainsPrediction",
    "ConditionalEntropy",
    "ConditionedReinforcementStrength",
    "CrossElasticityMatrix",
    "CrossPriceElasticity",
    "DelayReductionPrediction",
    "DemandParameters",
    "DiscriminationRatio",
    "EZDiffusionParameters",
    "ExclusiveChoiceResult",
    "ExponentialGradientParameters",
    "ExtinctionBurstResult",
    "ForgettingFit",
    "ForgettingFunction",
    "GaussianGradientParameters",
    "GaussianHMMFit",
    "HMMSegment",
    "HierarchicalGMLFit",
    "HyperbolicDiscountingParameters",
    "HyperbolicProbabilityDiscountingParameters",
    "HyperboloidDiscountingParameters",
    "IRTAutocorrelation",
    "IRTBreakpointResult",
    "IRTBreakpointStatus",
    "IRTSpectrum",
    "IndifferencePoint",
    "IntervalRecord",
    "KilleenLawParameters",
    "LagVariabilityMetrics",
    "LatencyMetrics",
    "LogSurvivorBilinearFit",
    "LogSurvivorCurve",
    "MarkovOrderEstimate",
    "MatchingParameters",
    "MomentumParameters",
    "MonetaryChoiceItem",
    "MonetaryChoiceLadderScore",
    "MonetaryChoiceScore",
    "ObservingMetrics",
    "PRClassification",
    "PRPMetrics",
    "PauseBreakpointResult",
    "PeakShiftResult",
    "PeakRateFunctionMetrics",
    "PeakTrialBinnedMetrics",
    "PeakTrialLHLMetrics",
    "PeakTrialMLEMetrics",
    "PreferencePulse",
    "PulsePoint",
    "PhaseSummary",
    "PsychometricFit",
    "PunishmentMetrics",
    "ROCCurve",
    "RandomizationTest",
    "RenewalMetrics",
    "CompoundRescorlaWagner",
    "CompoundTrace",
    "CompoundTrial",
    "CompoundTrialRecord",
    "RescorlaWagnerParameters",
    "ResurgenceMetrics",
    "RetentionIntervalPoint",
    "ReversalMetrics",
    "ReversalPhase",
    "RunMetrics",
    "ScalarPropertyTest",
    "ScalarTimingResult",
    "SchneiderTwoStateResult",
    "SignalDetectionMetrics",
    "SingleAlternativeMatchingParameters",
    "SingleCaseSeries",
    "StaySwitchMetrics",
    "TauURow",
    "TauUTable",
    "NonOverlapResult",
    "NonsystematicDiscountingCheck",
    "nap",
    "nonoverlap",
    "pnd",
    "select_phases",
    "tau",
    "tau_u",
    "tau_u_table",
    "PhaseContrast",
    "PhaseDescriptives",
    "VisualAnalysis",
    "contrast_phases",
    "describe_phases",
    "visual_analysis",
    "StepType",
    "LawsOfCovariancePrediction",
    "MatchingInductionParameters",
    "SurvivalCurve",
    "TDLearningTrace",
    "TimeMatchingParameters",
    "TrackingIndex",
    "TrackingType",
    "UnitPriceElasticity",
    "VariabilityMetrics",
    "WinStayLoseShift",
    "WithinSessionDynamics",
    "analyze_avoidance",
    "analyze_bouts",
    "analyze_clock_drift",
    "analyze_forgetting",
    "analyze_fr_runs",
    "analyze_lag_variability",
    "analyze_latencies",
    "analyze_peak_rate_function",
    "analyze_peak_trial_binned",
    "analyze_peak_trial_lhl",
    "analyze_peak_trial_mle",
    "analyze_prps",
    "analyze_punishment",
    "analyze_renewal",
    "analyze_resurgence",
    "analyze_reversals",
    "analyze_scalar_timing",
    "analyze_stay_switch",
    "analyze_win_stay_lose_shift",
    "analyze_within_session",
    "assess_scalar_property",
    "bin_response_rates",
    "check_cod_compliance",
    "check_nonsystematic_discounting",
    "compute_block_entropy",
    "compute_conditional_entropy",
    "compute_cross_elasticity_matrix",
    "compute_irt_autocorrelation",
    "compute_irt_spectrum",
    "classify_choice_mode",
    "classify_pr_schedule",
    "classify_renewal_design",
    "clock_drift_from_okl",
    "cohens_kappa",
    "compute_choice_allocation",
    "compute_conditioned_reinforcement_strength",
    "compute_cross_price_elasticity",
    "compute_discrimination_ratio",
    "compute_lag_pass_rate",
    "compute_latencies",
    "compute_log_survivor",
    "compute_observing_metrics",
    "compute_prps",
    "compute_quarter_life",
    "compute_roc",
    "compute_sdt",
    "compute_tracking_index",
    "compute_preference_pulse",
    "compute_u_value",
    "compute_unit_prices",
    "detect_breakpoint",
    "detect_pause_breakpoint",
    "detect_exclusive_choice",
    "detect_extinction_burst",
    "detect_peak_shift",
    "estimate_markov_order",
    "estimate_indifference_point",
    "estimate_irt_breakpoint",
    "estimate_matching_parameters",
    "estimate_resistance_to_change",
    "estimate_single_observation_gml",
    "estimate_time_matching_parameters",
    "exact_count_agreement",
    "extract_step_ratios",
    "expected_time_to_reinforcement",
    "fit_bilinear_log_survivor",
    "fit_ez_diffusion",
    "fit_exponential_demand",
    "fit_exponential_gradient",
    "fit_forgetting_function",
    "fit_gaussian_gradient",
    "fit_gaussian_hmm",
    "fit_hierarchical_gml",
    "fit_hyperbolic_discounting",
    "fit_hyperbolic_probability_discounting",
    "fit_hyperboloid_discounting",
    "fit_killeen_law",
    "fit_matching_with_induction",
    "fit_psychometric",
    "fit_rescorla_wagner",
    "simulate_compound_rescorla_wagner",
    "fit_single_alternative_matching",
    "fit_unit_price_elasticity",
    "indifference_k",
    "interval_agreement",
    "kaplan_meier",
    "nonoccurrence_agreement",
    "occurrence_agreement",
    "alternating_randomization_test",
    "multiple_baseline_randomization_test",
    "phase_randomization_test",
    "predict_concurrent_chains_choice",
    "predict_delay_reduction_choice",
    "preference_pulse_from_records",
    "predict_log_ratio_with_induction",
    "predict_resurgence_laws_of_covariance",
    "record_intervals",
    "schneider_two_state",
    "score_monetary_choice",
    "simulate_rescorla_wagner",
    "simulate_td_zero",
    "total_count_agreement",
]
