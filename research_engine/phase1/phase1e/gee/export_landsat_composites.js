// Hyderabad Phase 1E — Landsat Collection 2 Level-2 annual surface-reflectance composites.
// Exports calendar-year composites for 2000, 2005, 2010, 2015, 2020, 2025 and partial 2026 YTD.
// All sensors are harmonised to blue/green/red/nir/swir1/swir2 reflectance band names.
// This is an input-feature archive, not a built-up classification. Train/validate a classifier separately.

var approvedBoundaryAsset = 'REPLACE_WITH_APPROVED_HMDA2008_ASSET_ID';
var frameName = 'hmda2008';
var boundaryReleaseId = 'REPLACE_WITH_PHASE1D_RELEASE_ID';
var exportFolder = 'Hyderabad_Phase1E';
var exportCrs = 'EPSG:32644';
var exportScale = 30;
var epochs = [2000, 2005, 2010, 2015, 2020, 2025];
if (approvedBoundaryAsset.indexOf('REPLACE_') === 0 || boundaryReleaseId.indexOf('REPLACE_') === 0) {
  throw new Error('Set the approved Phase 1D asset ID and boundary release ID before running.');
}
var aoi = ee.FeatureCollection(approvedBoundaryAsset);
var region = aoi.geometry();

function qaMask(img, includeCirrus) {
  var qa = img.select('QA_PIXEL');
  var mask = qa.bitwiseAnd(1 << 0).eq(0)
    .and(qa.bitwiseAnd(1 << 1).eq(0))
    .and(qa.bitwiseAnd(1 << 3).eq(0))
    .and(qa.bitwiseAnd(1 << 4).eq(0))
    .and(qa.bitwiseAnd(1 << 5).eq(0));
  if (includeCirrus) mask = mask.and(qa.bitwiseAnd(1 << 2).eq(0));
  return mask.and(img.select('QA_RADSAT').eq(0));
}
function prepL57(img) {
  var sr = img.select(['SR_B1','SR_B2','SR_B3','SR_B4','SR_B5','SR_B7'],
                      ['blue','green','red','nir','swir1','swir2'])
    .multiply(0.0000275).add(-0.2);
  return sr.updateMask(qaMask(img, false)).copyProperties(img, ['system:time_start']);
}
function prepL89(img) {
  var sr = img.select(['SR_B2','SR_B3','SR_B4','SR_B5','SR_B6','SR_B7'],
                      ['blue','green','red','nir','swir1','swir2'])
    .multiply(0.0000275).add(-0.2);
  return sr.updateMask(qaMask(img, true)).copyProperties(img, ['system:time_start']);
}
function makeCollection(start, end) {
  var l5 = ee.ImageCollection('LANDSAT/LT05/C02/T1_L2').filterBounds(region).filterDate(start,end).map(prepL57);
  var l7 = ee.ImageCollection('LANDSAT/LE07/C02/T1_L2').filterBounds(region).filterDate(start,end).map(prepL57);
  var l8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2').filterBounds(region).filterDate(start,end).map(prepL89);
  var l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2').filterBounds(region).filterDate(start,end).map(prepL89);
  return l5.merge(l7).merge(l8).merge(l9);
}
function exportEpoch(year, start, end, status) {
  var collection = makeCollection(start, end);
  collection.size().evaluate(function(n) {
    if (!n || n === 0) { print('SKIPPED — no Landsat scenes', year); return; }
    var composite = collection.median();
    var ndvi = composite.normalizedDifference(['nir','red']).rename('NDVI');
    var ndbi = composite.normalizedDifference(['swir1','nir']).rename('NDBI');
    var count = ee.Image.constant(n).rename('scene_count').toInt16();
    var output = composite.addBands(ndvi).addBands(ndbi).addBands(count).clip(region);
    var suffix = frameName + '_' + boundaryReleaseId.replace(/[^A-Za-z0-9_-]/g, '_');
    Export.image.toDrive({
      image: output,
      description: 'HYD_LANDSAT_SR_' + year + '_' + suffix,
      folder: exportFolder,
      fileNamePrefix: 'landsat_sr_composite_' + year + '_' + frameName,
      region: region, crs: exportCrs, scale: exportScale,
      maxPixels: 1e13, fileFormat: 'GeoTIFF',
      formatOptions: {cloudOptimized: true}
    });
    print('Queued Landsat composite', year, 'scenes', n, 'temporal status', status);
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
    epochs.forEach(function(y) {
      exportEpoch(y, ee.Date.fromYMD(y,1,1), ee.Date.fromYMD(y+1,1,1), 'calendar_year_median');
    });
    exportEpoch(2026, ee.Date('2026-01-01'), ee.Date('2026-12-10'), 'partial_year_ytd_through_2026_12_09');
    });
  });
});
