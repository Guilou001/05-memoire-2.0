// Une ligne par mois. Les taux partagent les mêmes ordres cibles, jamais le capital net.
#include <cmath>
#include <cstddef>

extern "C" int simulate_fees(std::size_t months, std::size_t assets, std::size_t rates,
                              const double *weights, const double *returns,
                              const double *fees, double *net) noexcept {
    for (std::size_t t = 0; t < months; ++t) {
        const auto pos = t * assets;
        double gross = 0;
        for (std::size_t j = 0; j < assets; ++j)
            gross += weights[pos+j] * returns[pos+j];
        for (std::size_t k = 0; k < rates; ++k)
            net[t*rates+k] = 0;
        // La valeur détenue avant ordre est rapportée au capital après frais de chaque scénario.
        for (std::size_t j = 0; j < assets; ++j) {
            const auto i = pos+j;
            const double held = t == 0 ? 0 : weights[i-assets] * (1 + returns[i-assets]);
            for (std::size_t k = 0; k < rates; ++k) {
                const double prior = t == 0 ? 0 : held / (1 + net[(t-1)*rates+k]);
                net[t*rates+k] += std::fabs(weights[i]-prior);
            }
        }
        for (std::size_t k = 0; k < rates; ++k) {
            auto &r = net[t*rates+k];
            r = gross - fees[k] * r;
            if (!std::isfinite(r) || r <= -1) return 1;
        }
    }
    return 0;
}
