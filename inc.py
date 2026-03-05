import geopandas as gpd
from gasanalytics.sql import query_mssql
from gasanalytics.geo import create_geo_data_frame_from_wkt, create_geo_data_frame_from_lat_lon
import matplotlib.pyplot as plt 
import contextily as ctx
def get_report_labels(report_id):
    query = f"""SELECT 
        r.id as ReportId,
        STRING_AGG(l.Title, ' | ')  AS ReportLabel
    FROM Report r 
    JOIN Customer c ON c.id = r.CustomerId 
    JOIN ReportLabel rl ON rl.ReportId = r.Id 
    JOIN Label l ON l.Id = rl.LabelId 
    WHERE 
    r.id = '{report_id}'
    GROUP BY
    r.id"""
    return query


def get_report_boundary(report_id):
    query = f"""
    SELECT RA.ReportId as ReportId,
    RA.Shape.STAsText() as BoundaryWkt4326
    FROM ReportArea RA
    WHERE RA.ReportId = '{report_id}'
    """
    return query

def emission_sources_table_query_given_report_id(report_id=None):
    # Base query with necessary joins and conditions for label "Final Checkbox"
    query = f"""
    SELECT C.Name                                  AS CustomerName,
        CASE
                WHEN ReportType.Description = 'Compliance' THEN CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
                WHEN ReportType.Description = 'Emissions' THEN CONCAT('ER-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
                ELSE CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
        END AS ReportName,
        R.ReportTitle,
        R.DateStarted AS ReportDate,
        UPPER(CONVERT(NVARCHAR(50), ES.Id))     AS EmissionSourceId,
        ES.Lisa.STAsText()                  AS LisaWkt4326,
        ES.UniqueIdentifier, 
        R.BuildNumber AS ReportBuildNumber,
        RAC.AssetLengthKM AS ReportAssetLengthKm,
        RA.ExternalId AS BoundaryName,
        RFOVA.Shape.STAsText() AS RFOVAWkt4326,
        RC.PercentCoverageAssets AS ReportPercentCoverageAssets,
        RAC.AssetLengthKM * RC.PercentCoverageAssets AS AssetCoveredLengthKm,
        ES.CH4,
        ES.ClassificationConfidence,
        ES.Disposition,
        EADT.Name AS EthaneDisposition,
        ES.DetectionProbability,
        ES.EmissionRate,
        ES.EmissionRateAMean,
        ES.EmissionRateAStd,
        ES.EmissionRateGMean,
        ES.EmissionRateGStd,
        ES.EmissionRateLowerBound,
        ES.EmissionRateUpperBound,
        ES.EthaneRatio,
        ES.EthaneRatioUncertainty,
        ES.GeocodeAddress,
        ES.GpsLatitude,
        ES.GpsLongitude,
        ES.IsFiltered,
        ES.MaxAmplitude,
        ES.MaxCarSpeed,
        ES.MaxWindSpeed,
        ES.MinWindSpeed,
        ES.NumberOfPasses,
        ES.NumberOfPeaks,
        ES.PeakNumber,
        ROUND(CAST(ES.NumberOfPeaks AS FLOAT) / NULLIF(CAST(ES.NumberOfPasses AS FLOAT), 0), 2) AS Persistence,
        ES.PriorityScore,
        ES.RankingGroup,
        ES.ReportId,
        ES.RepresentativePeakId,
        ES.RepresentativeEmissionRate,
        ES.RepresentativeBinLabel,
        ES.PriorityScore2,
        STUFF((SELECT DISTINCT ' | ' + L.Title
                    FROM ReportLabel RL
                    INNER JOIN Label L ON RL.LabelId = L.Id
                    WHERE RL.ReportId = R.Id AND RL.IsActive = 1
                    FOR XML PATH(''), TYPE).value('.', 'NVARCHAR(MAX)'), 1, 2, '') AS Labels,
                (SELECT COUNT(DISTINCT L.Title)
                FROM ReportLabel RL
                INNER JOIN Label L ON RL.LabelId = L.Id
                WHERE RL.ReportId = R.Id AND RL.IsActive = 1) AS NumberOfLabels,
        TZ.Description AS CommonTimeZone
    FROM Customer C
                JOIN Report R ON C.Id = R.CustomerID
                JOIN EmissionSource ES ON R.Id = ES.ReportId
                JOIN EthaneAnalysisDispositionTypes EADT ON ES.Disposition = EADT.Id
                LEFT JOIN ReportCompliance RC ON R.Id = RC.ReportId
                LEFT JOIN ReportStatusType RST ON R.ReportStatusTypeId = RST.Id
                LEFT JOIN ReportArea RA ON R.Id = RA.ReportId
                LEFT JOIN ReportAreaCovered RAC ON R.Id = RAC.ReportId
                LEFT JOIN ReportFieldOfViewAggregated RFOVA ON R.Id = RFOVA.ReportId
                INNER JOIN ReportType ON R.ReportTypeId = ReportType.Id
                INNER JOIN TimeZone TZ ON R.TimeZoneId = TZ.Id
    AND R.Id = '{report_id}'
    AND (ES.Disposition = 1 OR ES.Disposition = 3)"""

    return query

def generate_survey_query_given_report_id(report_id):
    query = f"""
    SELECT
        UPPER(C.Name) CustomerName,
        CASE
            WHEN ReportType.Description = 'Compliance' THEN CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
            WHEN ReportType.Description = 'Emissions' THEN CONCAT('ER-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
            ELSE CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
        END AS ReportName,
        R.Id AS ReportId,
        S.Tag,
        U.UserName,
        RA.ExternalId AS BoundaryName,
        A.SerialNumber AnalyzerSerialNumber,
        S.StartDateTime AS StartDateTimeSurvey,
        S.EndDateTime   AS EndDateTimeSurvey,
        U.FirstName UserFirstName,
        U.LastName UserLastName,
        S.Id AS SurveyId,
        S.StartDateTime,
        S.EndDateTime,
        S.StabilityClass,
        S.Status,
        S.BuildNumber,
        S.AnalyzerId,
        S.ReferenceGasBottleId,
        SU.Description SurveyorUnit,
        SMT.Description SurveyMode,
        S.DrivingLengthMeters / 1000 AS DrivingLengthKM,
        S.DrivingLengthMeters / 1000 * 0.621371 AS DrivingLengthMiles,
        ROUND((SELECT SUM(DurationSeconds) FROM Segment WHERE SurveyId = S.Id AND Mode = 0), 0) DurationSeconds,
        S.StartEpoch,
        S.EndEpoch,
        L.Description AS Zone ,
        TZ.Description AS TimeZone
    FROM Customer C
        INNER JOIN [User] U ON C.Id = U.CustomerId
        INNER JOIN Survey S ON U.Id = S.UserId
        INNER JOIN ReportDrivingSurvey RDS on S.Id = RDS.SurveyId
        INNER JOIN Report R on RDS.ReportId = R.Id
        INNER JOIN ReportType ON R.ReportTypeId = ReportType.Id
        INNER JOIN Location L ON S.LocationId  = L.Id
        INNER JOIN TimeZone TZ ON U.TimeZoneId = TZ.Id
        LEFT JOIN Analyzer A ON S.AnalyzerId = A.Id
        LEFT JOIN SurveyorUnit SU on S.SurveyorUnitId = SU.Id
        LEFT JOIN SurveyModeType SMT on S.SurveyModeTypeId = SMT.Id
        LEFT JOIN ReportArea RA ON R.Id = RA.ReportId
    WHERE R.Id  = '{report_id}'
    """
    return query

def get_peak_time_given_report_id(report_id):
    query = f"""SELECT 
    es.ReportId as ReportId,
    R.DateStarted as ReportDate,
    es.Id as EmissionSourceId,
    es.Disposition,
    es.IsFiltered,
    RA.ExternalId AS BoundaryName,
    p.Id as PeakId,
    p.EpochTime as EpochTime
    FROM EmissionSource es
    LEFT JOIN peak p ON es.RepresentativePeakId = p.id
    LEFT JOIN Report r ON r.Id = es.ReportId 
    LEFT JOIN ReportArea RA ON r.Id = RA.ReportId
    where r.id = '{report_id}'"""
    return query


def get_datahub_boundary(boundary_name):
    query = f"""
    SELECT ST_AsText(vbt.geom) AS geometryWkt4326, 
    vbt.externalid as BoundaryName
    from xchange.v_boundary_tosce_2025_4326 vbt
    where vbt.externalid = '{boundary_name}'
    """
    return query

def get_overlapping_lisas(x,y, radius_meters=50):

    #Returns the dataframe with the overlaping circles comin from the lisas.
    #The input dataframe should have:
    # the LisaWkt4326 column 
    # the GpsLongitude and GpsLatitude columns
    # the EmissionSourceId column
    # Ensure we're working in a projected CRS for accurate distance calculations

    # Using Web Mercator (EPSG:3857) for meter-based calculations

    #Create the geo dataframes for the Lisa and the center
    x_geo_dataframe = create_geo_data_frame_from_wkt(x)
    y_geo_dataframe = create_geo_data_frame_from_wkt(y)  
    x_center_geo = create_geo_data_frame_from_lat_lon(x)
    y_center_geo = create_geo_data_frame_from_lat_lon(y)

    x_center_geo_projected = x_center_geo.to_crs(epsg=3857)
    y_center_geo_projected = y_center_geo.to_crs(epsg=3857)

    # Create 50-meter buffer circles around each point
    circles_x = x_center_geo_projected.copy()
    circles_x['geometry'] = circles_x.geometry.buffer(radius_meters)

    circles_y = y_center_geo_projected.copy()
    circles_y['geometry'] = circles_y.geometry.buffer(radius_meters)

    # Convert back to WGS84 for mapping
    circles_x_wgs84 = circles_x.to_crs(epsg=4326)
    circles_y_wgs84 = circles_y.to_crs(epsg=4326)
    res_intersection = gpd.overlay(circles_x_wgs84, circles_y_wgs84, how='intersection')

    res_intersection['lisa_x'] = res_intersection['EmissionSourceId_1'].apply(lambda eis: x_geo_dataframe.loc[x_geo_dataframe['EmissionSourceId'] == eis].iloc[0]['geometry'])
    res_intersection['lisa_y'] = res_intersection['EmissionSourceId_2'].apply(lambda eis: y_geo_dataframe.loc[y_geo_dataframe['EmissionSourceId'] == eis].iloc[0]['geometry'])
    res_intersection['center_x'] = res_intersection['EmissionSourceId_1'].apply(lambda eis: x_center_geo.loc[x_center_geo['EmissionSourceId'] == eis].iloc[0]['geometry'])
    res_intersection['center_y'] = res_intersection['EmissionSourceId_2'].apply(lambda eis: y_center_geo.loc[y_center_geo['EmissionSourceId'] == eis].iloc[0]['geometry'])
    cond1 = gpd.GeoSeries(res_intersection['lisa_y']).contains(gpd.GeoSeries(res_intersection['center_x']))
    cond2 = gpd.GeoSeries(res_intersection['lisa_x']).contains(gpd.GeoSeries(res_intersection['center_y']))
    overlapping_lisas = res_intersection[cond1 & cond2].reset_index(drop=True)
    return overlapping_lisas

def plot_overlapping_lisas(final):
    final_size = int(len(final)/2)
    fig, ax_map = plt.subplots(2,final_size,figsize=(15, 15), layout='constrained')
    ax_map = ax_map.flatten()
    for i, row in final.iterrows():
        
        lisa_2025_geo = gpd.GeoSeries(row['lisa_x'],crs='EPSG:4326')
        lisa_2026_geo = gpd.GeoSeries(row['lisa_y'],crs='EPSG:4326')
        #create a box clip with the center of the lisa and 100 mts arround
        
        lis_2025_3857 = lisa_2025_geo.to_crs(epsg=3857)
        lis_2026_3857 = lisa_2026_geo.to_crs(epsg=3857)
        # 100m bounding box
        center_2025 = lis_2025_3857.iloc[0].centroid
        buffer_size_x = 350
        buffer_size_y = 350
        minx = center_2025.x - buffer_size_x / 2
        maxx = center_2025.x + buffer_size_x / 2
        miny = center_2025.y - buffer_size_y / 2
        maxy = center_2025.y + buffer_size_y / 2
        bbox = gpd.GeoSeries.from_wkt(
        [f"""
        POLYGON((
            {minx} {miny},
            {minx} {maxy},
            {maxx} {maxy},
            {maxx} {miny},
            {minx} {miny}
        ))
        """],
        crs='EPSG:3857'
        )
        bbox.plot(ax=ax_map[i], color='green', alpha=0)
        lis_2025_3857.plot(ax=ax_map[i], color='red', alpha=0.5)
        lis_2026_3857.plot(ax=ax_map[i], color='blue', alpha=0.5)
        ctx.add_basemap(ax_map[i], source=ctx.providers.Esri.WorldImagery)
        ax_map[i].set_axis_off()