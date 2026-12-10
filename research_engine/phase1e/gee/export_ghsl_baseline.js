// Hyderabad Phase 1E — GHSL built-up surface and population exports.
// Run in the Earth Engine Code Editor after replacing the approved asset ID.
// Do not export until Phase 1D legal boundary sign-off is complete.

var approvedBoundaryAsset = 'REPLACE_WITH_APPROVED_HMDA2008_ASSET_ID';
var frameName = 'hmda2008';
var boundaryReleaseId = 'REPLACE_WITH_PHASE1D_RELEASE_ID';
var exportFolder = 'Hyderabad_Phase1E';
var exportCrs = 'EPSG:32644';
var exportScale = 100;
var historicalEpochs = [2000, 2005, 2010, 2015, 2020];
var projectionEpochs = [2025]; // GHSL 2025 is a projection, not an observed 2025 map.

if (approvedBoundaryAsset.indexOf('REPLACE_') === 0 || boundaryReleaseId.indexOf('REPLACE_') === 0) {
  throw new Error('Set the approved Phase 1D asset ID and boundary release ID before running.');
}

var aoi = ee.FeatureCollection(approvedBoundaryAsset);
var region = aoi.geometry();
var statuses = aoi.aggregate_array('boundary_status').distinct();
var releaseIds = aoi.aggregate_array('boundary_release_id').distinct();
var featureCount = aoi.size();

featureCount.evaluate(function(nFeatures) {
  statuses.evaluate(function(statusValues) {
    releaseIds.evaluate(function(ids) {
    if (!nFeatures || nFeatures < 1 || !statusValues || statusValues.length !== 1 || statusValues[0] !== 'approved_for_research' || !ids || ids.length !== 1 || ids[0] !== boundaryReleaseId) {
      throw new Error('Boundary approval metadata does not match the supplied release ID.');
    }
    Map.centerObject(aoi, 9);
    Map.addLayer(aoi, {}, frameName + ' approved boundary');

    var epochs = historicalEpochs.concat(projectionEpochs);
    epochs.forEach(function(year) {
      var temporalStatus = year <= 2020 ? 'historical_estimate' : 'model_projection';
      var built = ee.Image('JRC/GHSL/P2023A/GHS_BUILT_S/' + year)
        .select('built_surface').clip(region);
      var pop = ee.Image('JRC/GHSL/P2023A/GHS_POP/' + year)
        .select('population_count').clip(region);
      var suffix = frameName + '_' + boundaryReleaseId.replace(/[^A-Za-z0-9_-]/g, '_');

      Export.image.toDrive({
        image: built,
        description: 'HYD_GHSL_BUILT_' + year + '_' + suffix,
        folder: exportFolder,
        fileNamePrefix: 'ghsl_built_surface_' + year + '_' + frameName,
        region: region, crs: exportCrs, scale: exportScale,
        maxPixels: 1e13, fileFormat: 'GeoTIFF',
        formatOptions: {cloudOptimized: true}
      });
      Export.image.toDrive({
        image: pop,
        description: 'HYD_GHSL_POP_' + year + '_' + suffix,
        folder: exportFolder,
        fileNamePrefix: 'ghsl_population_' + year + '_' + frameName,
        region: region, crs: exportCrs, scale: exportScale,
        maxPixels: 1e13, fileFormat: 'GeoTIFF',
        formatOptions: {cloudOptimized: true}
      });
      print('Queued GHSL epoch', year, 'temporal status', temporalStatus);
    });
    });
  });
});
