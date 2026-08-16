from . import apollo, netmeds, onemg, pharmeasy

ADAPTERS = {
    "1mg": onemg.adapt,
    "pharmeasy": pharmeasy.adapt,
    "netmeds": netmeds.adapt,
    "apollo": apollo.adapt,
}

PHARMACIES = list(ADAPTERS)
