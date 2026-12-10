// Hyderabad Phase 1E — Dynamic World annual seasonal composites and confidence sensitivity.
// Annual window: July 1–November 1. 2026 is partial year-to-date through 2026-12-10.
// Confidence sensitivity: 0.50, 0.60 and 0.70 top-class probability.

var approvedBoundaryAsset = 'REPLACE_WITH_APPROVED_HMDA2008_ASSET_ID';
var frameName = 'hmda2008';
var boundaryReleaseId = 'REPLACE_WITH_PHASE1D_RELEASE_ID';
var exportFolder = 'Hyderabad_Phase1E';
var exportCrs = 'EPSG:32644';
var exportScale = 10;
var fullYears = [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025];
var classNames = ['water','trees','grass','flooded_vegetation','crops','shrub_and_scrub','built','bare','snow_and_ice'];
var thresholds = [0.50, 0.60, 0.70];
if (approvedBoundaryAsset.indexOf('REPLACE_') === 0 || boundaryReleaseId.indexOf('REPLACE_') === 0) {
  throw new Error('Set the approved Phase 1D asset ID and boundary release ID before running.');
}
var aoi = ee.FeatureCollection(approvedBoundaryAsset);
var region = aoi.geometry();

function exportYear(year, start, end, temporalStatus) {
  var collection = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1')
    .filterBounds(region).filterDate(start, end);
  collection.size().evaluate(function(n) {
    if (!n || n === 0) {
      print('SKIPPED — no Dynamic World scenes for', year, start, end);
      return;
    }
    var probabilities = collection.select(classNames).mean();
    var topProbability = probabilities.reduce(ee.Reducer.max()).rename('top_probability');
    var label = probabilities.toArray().arrayArgmax().arrayGet([0])
      .rename('label_from_mean_probabilities').toInt8();
    var output = probabilities.addBands(label).addBands(topProbability);
    thresholds.forEach(function(t) {
      var tag = String(Math.round(t * 100));
      output = output.addBands(label.updateMask(topProbability.gte(t)).rename('label_conf_' + tag));
    });
    var suffix = frameName + '_' + boundaryReleaseId.replace(/[^A-Za-z0-9_-]/g, '_');
    Export.image.toDrive({
      image: output.clip(region),
      description: 'HYD_DYNAMIC_WORLD_' + year + '_' + suffix,
      folder: exportFolder,
      fileNamePrefix: year === 2026 ? 'dynamic_world_2026_ytd_' + frameName : 'dynamic_world_' + year + '_july_october_' + frameName,
      region: region, crs: exportCrs, scale: exportScale,
      maxPixels: 1e13, fileFormat: 'GeoTIFF',
      formatOptions: {cloudOptimized: true}
    });
    print('Queued Dynamic World', year, 'scene count', n, 'temporal status', temporalStatus);
  });
}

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
    fullYears.forEach(function(y) {
      exportYear(y, ee.Date.fromYMD(y, 7, 1), ee.Date.fromYMD(y, 11, 1), 'annual_seasonal_composite');
    });
    // Not a complete annual observation; keep out of annual trend comparisons.
    exportYear(2026, ee.Date('2026-01-01'), ee.Date('2026-12-10'), 'partial_year_ytd_through_2026_12_09');
    });
  });
});
