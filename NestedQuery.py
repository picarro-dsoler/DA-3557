import logging
import os
import time
import pandas as pd
from apps_dal_sql.sessionfactory import SessionFactory
from apps_dal_sql.cursorfactory import CursorFactory
from dotenv import load_dotenv
from PicarroDB import *
load_dotenv(override=True)

class NestedQuery:
    def __init__(self, query_1, query_2):
        self.query_1 = query_1
        self.query_2 = query_2
        self.parent = None
        self.child = None

    
    def execute(self,conn):
        df = None
        with conn.engine.connect() as connection:
            connection.execute(self.query_1)
            df = pd.read_sql(sql=self.query_2, con=connection)
        return df

def getReportLabels(report_table):
    query = f"""
    SELECT R.Id AS ReportId,    
        STRING_AGG(L.Title, ' | ') AS Label
    FROM Report R
    LEFT JOIN ReportLabel RL ON R.Id = RL.ReportId
    LEFT JOIN Label L ON RL.LabelId = L.Id
    WHERE R.Id IN (SELECT ReportId FROM {report_table}) AND
    RL.IsActive = 1
    GROUP BY R.Id
    """
    return query
def emission_sources_table_query(report_table):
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
        ES.UniqueIdentifier, 
        R.BuildNumber AS ReportBuildNumber,
        ES.Lisa.STAsText() AS LisaWkt4326,
        RAC.AssetLengthKM AS ReportAssetLengthKm,
        RC.PercentCoverageAssets AS ReportPercentCoverageAssets,
        RA.ExternalId AS BoundaryName,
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
        ES.PriorityScore2
    FROM Customer C
                JOIN Report R ON C.Id = R.CustomerID
                JOIN EmissionSource ES ON R.Id = ES.ReportId
                JOIN EthaneAnalysisDispositionTypes EADT ON ES.Disposition = EADT.Id
                LEFT JOIN ReportCompliance RC ON R.Id = RC.ReportId
                LEFT JOIN ReportStatusType RST ON R.ReportStatusTypeId = RST.Id
                LEFT JOIN ReportArea RA ON R.Id = RA.ReportId
                LEFT JOIN ReportAreaCovered RAC ON R.Id = RAC.ReportId
                INNER JOIN ReportType ON R.ReportTypeId = ReportType.Id
    WHERE R.Id IN (SELECT ReportId FROM {report_table}) 
    AND (ES.Disposition = 1 OR ES.Disposition = 3)"""

    return query

def emission_sources_table_query_given_report_id(report_table):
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
        ES.PriorityScore2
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
    WHERE R.Id IN (SELECT ReportId FROM {report_table}) 
    AND (ES.Disposition = 1 OR ES.Disposition = 3)"""

    return query

def generate_survey_query_given_report_id(report_table):
    query = f"""
    SELECT
        UPPER(C.Name) CustomerName,
        CASE
            WHEN ReportType.Description = 'Compliance' THEN CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
            WHEN ReportType.Description = 'Emissions' THEN CONCAT('ER-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
            ELSE CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
        END AS ReportName,
        R.Id AS ReportId,
        S.Id AS SurveyId,
        S.Tag,
        U.UserName,
        RA.ExternalId AS BoundaryName,
        A.SerialNumber AnalyzerSerialNumber,
        S.StartDateTime AS StartDateTimeSurvey,
        S.EndDateTime   AS EndDateTimeSurvey,
        U.FirstName UserFirstName,
        U.LastName UserLastName,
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
    WHERE R.Id  IN (SELECT ReportId FROM {report_table})
    """
    return query

def get_FOV(report_id):
    query = f"""
    SELECT
        R.Id AS ReportId,
        RFOVA.Shape.STAsText() AS RFOVAWkt4326,
        RA.ExternalId AS BoundaryName
    FROM Report R
    LEFT JOIN ReportFieldOfViewAggregated RFOVA ON R.Id = RFOVA.ReportId
    LEFT JOIN ReportArea RA ON R.Id = RA.ReportId
    WHERE R.Id = '{report_id}'
    """
    return query
def get_final_reports(customer_name, years=None, table_name = None):
    year_filter = ""
    if years:
        years_str = ", ".join(str(year) for year in years)
        year_filter = f"AND YEAR(R.DateStarted) IN ({years_str})"

    if table_name is not None:
        into_clause = f"INTO {table_name}"
    else:
        into_clause = ""

    query = f"""
    SELECT 
        C.Name AS CustomerName,
        CASE
            WHEN ReportType.Description = 'Compliance' THEN CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
            WHEN ReportType.Description = 'Emissions' THEN CONCAT('ER-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
            ELSE CONCAT('CR-', SUBSTRING(CONVERT(nvarchar(50), R.Id), 1, 6))
        END AS ReportName,
        R.Id AS ReportId,
        R.ReportTitle AS ReportTitle,
        L.Title AS Label,
        R.DateStarted AS ReportDate,
        RA.ExternalId AS BoundaryName
    {into_clause}
    FROM
        Report R
    LEFT JOIN Customer C ON
        R.CustomerId = C.Id
    LEFT JOIN ReportLabel RL ON
        R.Id = RL.ReportId
    LEFT JOIN Label L ON
        RL.LabelId = L.Id
    LEFT JOIN ReportType ON
        R.ReportTypeId = ReportType.Id
    LEFT JOIN ReportArea RA ON R.Id = RA.ReportId
    WHERE
        LOWER(C.Name) = LOWER('{customer_name}')
        AND L.Title = 'Final Checkbox'
        AND RL.IsActive = 1
        {year_filter}
    """
    return query




    