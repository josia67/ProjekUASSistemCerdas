class Buku{
    String id;
    int arrival;
    String condition;
    double needDays;
    int verified;

    String keputusan;
    String alasan;
    int grup; // 0: PRIORITAS, 1: Biasa 2: REview

    //ngebuat object buku
    public Buku(String id, int arrival, String condition, double needDays, int verified) {
        this.id = id;
        this.arrival = arrival;
        this.condition = condition;
        this.needDays = needDays;
        this.verified = verified;
    }
    
}

public class ReuseHubAgent {
    public static void main(String[] args) {
       
    }
}