namespace Download
{
    /// <summary>
    /// 文件信息数据类，用于绑定到DataGridView
    /// </summary>
    public class FileInfoItem
    {
        public string FileName { get; set; }
        public string FilePath { get; set; }
        public string FileSize { get; set; }
        public string AddTime { get; set; }
        public long FileSizeBytes { get; set; }
    }
}